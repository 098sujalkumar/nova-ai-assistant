"use client";

import { useCallback, useRef, useState } from "react";
import { uploadDocument, type UploadResponse } from "@/lib/api";

interface Props {
  onUploaded: () => void;
}

export default function UploadPanel({ onUploaded }: Props) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFiles = useCallback(
    async (files: FileList | null) => {
      if (!files?.length) return;
      setError(null);
      setUploading(true);

      const results: UploadResponse[] = [];
      for (const file of Array.from(files)) {
        if (!file.name.toLowerCase().endsWith(".pdf")) {
          setError("Only PDF files are supported");
          continue;
        }
        try {
          const result = await uploadDocument(file);
          results.push(result);
        } catch (err) {
          setError(err instanceof Error ? err.message : "Upload failed");
        }
      }

      if (results.length) {
        const ocrCount = results.filter((r) => r.ocr_applied).length;
        setStatus(
          `Uploaded ${results.length} file(s) · ${results.reduce((a, r) => a + r.chunks, 0)} chunks` +
            (ocrCount ? ` · OCR applied to ${ocrCount}` : "")
        );
        onUploaded();
      }
      setUploading(false);
    },
    [onUploaded]
  );

  return (
    <section className="panel upload-panel">
      <h2>Upload PDFs</h2>
      <div
        className={`dropzone ${dragging ? "dragging" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          multiple
          hidden
          onChange={(e) => handleFiles(e.target.files)}
        />
        <p className="drop-title">{uploading ? "Processing…" : "Drop PDFs here or click to browse"}</p>
        <p className="drop-sub">Supports multiple documents · OCR for scanned PDFs</p>
      </div>
      {status && <p className="status success">{status}</p>}
      {error && <p className="status error">{error}</p>}
    </section>
  );
}
