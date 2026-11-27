"use client";

import { useCallback, useEffect, useState } from "react";
import ChatPanel from "@/components/ChatPanel";
import DocumentList from "@/components/DocumentList";
import UploadPanel from "@/components/UploadPanel";
import { checkHealth, fetchDocuments, type DocumentInfo } from "@/lib/api";

export default function HomePage() {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [online, setOnline] = useState<boolean | null>(null);

  const refresh = useCallback(async () => {
    try {
      const docs = await fetchDocuments();
      setDocuments(docs);
    } catch {
      setDocuments([]);
    }
  }, []);

  useEffect(() => {
    refresh();
    checkHealth().then(setOnline);
  }, [refresh]);

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>AI Research Assistant</h1>
          <p>RAG · Hybrid Search · OCR · Streaming · Citations</p>
        </div>
        <span className={`badge ${online ? "ok" : online === false ? "err" : ""}`}>
          {online === null ? "Connecting…" : online ? "API Online" : "API Offline"}
        </span>
      </header>

      <main className="layout">
        <aside className="sidebar">
          <UploadPanel onUploaded={refresh} />
          <DocumentList
            documents={documents}
            selectedIds={selectedIds}
            onSelectionChange={setSelectedIds}
            onRefresh={refresh}
          />
        </aside>
        <ChatPanel documentIds={selectedIds.length ? selectedIds : null} />
      </main>
    </div>
  );
}
