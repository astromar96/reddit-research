import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";

import { api } from "../api/client";
import MarkdownPreview from "../components/MarkdownPreview";

export default function ExportView() {
  const { id } = useParams();
  const researchId = Number(id);

  const synth = useQuery({
    queryKey: ["synthesis", researchId],
    queryFn: () => api.latestSynthesis(researchId),
  });

  return (
    <>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 16 }}>
        <Link to={`/research/${researchId}`} className="muted">
          ← Back to research
        </Link>
        {synth.data && (
          <div className="row" style={{ flex: "0 0 auto" }}>
            <button
              className="secondary"
              onClick={() => navigator.clipboard.writeText(synth.data!.markdown)}
            >
              Copy
            </button>
            <a href={api.exportUrl(researchId)}>
              <button>Download .md</button>
            </a>
          </div>
        )}
      </div>

      {synth.isLoading && <p className="muted">Loading…</p>}
      {synth.error && <p className="muted">No synthesis yet. Go back and click "Generate study guide".</p>}

      {synth.data && (
        <>
          <div className="panel" style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
            <span><strong>Model:</strong> {synth.data.model}</span>
            <span><strong>Input tokens:</strong> {synth.data.input_tokens.toLocaleString()}</span>
            <span><strong>Cached:</strong> {synth.data.cached_input_tokens.toLocaleString()}</span>
            <span><strong>Output tokens:</strong> {synth.data.output_tokens.toLocaleString()}</span>
            <span className="muted">Generated {new Date(synth.data.created_at).toLocaleString()}</span>
          </div>
          <MarkdownPreview markdown={synth.data.markdown} />
        </>
      )}
    </>
  );
}
