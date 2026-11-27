"use client";

import type { Citation } from "@/lib/api";

interface Props {
  citations: Citation[];
}

export default function CitationsPanel({ citations }: Props) {
  if (!citations.length) return null;

  return (
    <div className="citations">
      <h4>Sources</h4>
      <ol>
        {citations.map((c, i) => (
          <li key={`${c.document_id}-${c.chunk_index}-${i}`}>
            <strong>{c.filename}</strong>
            {c.page != null && <span> · p.{c.page}</span>}
            {c.score != null && <span className="score"> · {(c.score * 100).toFixed(0)}% match</span>}
            <p>{c.content}{c.content.length >= 500 ? "…" : ""}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}
