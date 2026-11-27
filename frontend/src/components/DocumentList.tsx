"use client";

import { deleteDocument, type DocumentInfo } from "@/lib/api";

interface Props {
  documents: DocumentInfo[];
  selectedIds: string[];
  onSelectionChange: (ids: string[]) => void;
  onRefresh: () => void;
}

export default function DocumentList({
  documents,
  selectedIds,
  onSelectionChange,
  onRefresh,
}: Props) {
  const toggle = (id: string) => {
    if (selectedIds.includes(id)) {
      onSelectionChange(selectedIds.filter((x) => x !== id));
    } else {
      onSelectionChange([...selectedIds, id]);
    }
  };

  const selectAll = () => {
    onSelectionChange(documents.map((d) => d.document_id));
  };

  const clearSelection = () => onSelectionChange([]);

  const handleDelete = async (id: string) => {
    if (!confirm("Delete this document from the knowledge base?")) return;
    try {
      await deleteDocument(id);
      onSelectionChange(selectedIds.filter((x) => x !== id));
      onRefresh();
    } catch (err) {
      alert(err instanceof Error ? err.message : "Delete failed");
    }
  };

  return (
    <section className="panel doc-panel">
      <div className="panel-header">
        <h2>Documents ({documents.length})</h2>
        <div className="btn-group">
          <button type="button" className="btn ghost" onClick={selectAll}>
            All
          </button>
          <button type="button" className="btn ghost" onClick={clearSelection}>
            Clear
          </button>
        </div>
      </div>

      {documents.length === 0 ? (
        <p className="empty">No documents yet. Upload PDFs to get started.</p>
      ) : (
        <ul className="doc-list">
          {documents.map((doc) => (
            <li key={doc.document_id} className={selectedIds.includes(doc.document_id) ? "selected" : ""}>
              <label className="doc-row">
                <input
                  type="checkbox"
                  checked={selectedIds.includes(doc.document_id)}
                  onChange={() => toggle(doc.document_id)}
                />
                <span className="doc-info">
                  <span className="doc-name">{doc.filename}</span>
                  <span className="doc-meta">
                    {doc.pages} pages · {doc.chunks} chunks
                  </span>
                </span>
              </label>
              <button
                type="button"
                className="btn icon"
                title="Delete"
                onClick={() => handleDelete(doc.document_id)}
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
      <p className="hint">
        {selectedIds.length === 0
          ? "Searching all uploaded documents"
          : `Searching ${selectedIds.length} selected document(s)`}
      </p>
    </section>
  );
}
