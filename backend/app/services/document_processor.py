import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.config import settings


def _extract_text_with_ocr(pdf_path: Path) -> list[tuple[int, str]]:
    try:
        import pytesseract
        from pdf2image import convert_from_path
    except ImportError as exc:
        raise RuntimeError("OCR dependencies not installed") from exc

    pages: list[tuple[int, str]] = []
    images = convert_from_path(str(pdf_path), dpi=200)
    for page_num, image in enumerate(images, start=1):
        text = pytesseract.image_to_string(image).strip()
        pages.append((page_num, text))
    return pages


def _load_pdf(pdf_path: Path) -> tuple[list[Document], bool]:
    reader = PdfReader(str(pdf_path))
    total_text = ""
    for page in reader.pages:
        total_text += page.extract_text() or ""

    ocr_applied = False
    if settings.enable_ocr and len(total_text.strip()) < settings.ocr_min_text_length:
        ocr_pages = _extract_text_with_ocr(pdf_path)
        documents = [
            Document(
                page_content=text,
                metadata={"page": page_num, "source": pdf_path.name},
            )
            for page_num, text in ocr_pages
            if text.strip()
        ]
        ocr_applied = True
    else:
        loader = PyPDFLoader(str(pdf_path))
        documents = loader.load()
        for doc in documents:
            doc.metadata["source"] = pdf_path.name

    return documents, ocr_applied


def _registry_path() -> Path:
    return Path(settings.upload_dir) / "registry.json"


def load_registry() -> dict:
    path = _registry_path()
    if not path.exists():
        return {"documents": {}}
    return json.loads(path.read_text())


def save_registry(registry: dict) -> None:
    path = _registry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(registry, indent=2))


def process_pdf(file_bytes: bytes, filename: str) -> dict:
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    document_id = str(uuid.uuid4())
    safe_name = Path(filename).name
    pdf_path = upload_dir / f"{document_id}_{safe_name}"
    pdf_path.write_bytes(file_bytes)

    raw_docs, ocr_applied = _load_pdf(pdf_path)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(raw_docs)

    for idx, chunk in enumerate(chunks):
        chunk.metadata.update(
            {
                "document_id": document_id,
                "filename": safe_name,
                "chunk_index": idx,
                "page": chunk.metadata.get("page"),
            }
        )

    page_numbers = {doc.metadata.get("page") for doc in raw_docs if doc.metadata.get("page") is not None}

    registry = load_registry()
    registry["documents"][document_id] = {
        "document_id": document_id,
        "filename": safe_name,
        "pages": len(page_numbers) or len(raw_docs),
        "chunks": len(chunks),
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "file_path": str(pdf_path),
        "ocr_applied": ocr_applied,
        "content_hash": hashlib.sha256(file_bytes).hexdigest(),
    }
    save_registry(registry)

    return {
        "document_id": document_id,
        "filename": safe_name,
        "pages": registry["documents"][document_id]["pages"],
        "chunks": len(chunks),
        "ocr_applied": ocr_applied,
        "chunks_data": chunks,
    }


def list_documents() -> list[dict]:
    registry = load_registry()
    docs = []
    for doc in registry["documents"].values():
        docs.append(
            {
                "document_id": doc["document_id"],
                "filename": doc["filename"],
                "pages": doc["pages"],
                "chunks": doc["chunks"],
                "uploaded_at": doc["uploaded_at"],
            }
        )
    return sorted(docs, key=lambda d: d["uploaded_at"], reverse=True)


def delete_document(document_id: str) -> bool:
    registry = load_registry()
    doc = registry["documents"].pop(document_id, None)
    if not doc:
        return False
    save_registry(registry)
    file_path = Path(doc["file_path"])
    if file_path.exists():
        file_path.unlink()
    return True
