import { useQuery } from "@tanstack/react-query";

import { api, ScrapeJob } from "../api/client";

type Props = {
  researchId: number;
  jobId: number | null;
  onDone?: () => void;
};

export default function JobProgress({ researchId, jobId, onDone }: Props) {
  const { data } = useQuery({
    queryKey: ["job", researchId, jobId],
    queryFn: () => api.getJob(researchId, jobId!),
    enabled: jobId !== null,
    refetchInterval: (q) => {
      const s = (q.state.data as ScrapeJob | undefined)?.status;
      if (s === "done" || s === "failed") {
        onDone?.();
        return false;
      }
      return 2000;
    },
  });

  if (!jobId || !data) return null;

  const cls = data.status === "done" ? "ok" : data.status === "failed" ? "err" : "warn";
  return (
    <div className="panel">
      <h3>Scrape job #{data.id}</h3>
      <div className="row" style={{ alignItems: "baseline" }}>
        <span className={`pill ${cls}`}>{data.status}</span>
        <span className="muted">Fetched {data.items_fetched} items</span>
        {data.started_at && <span className="muted">Started {new Date(data.started_at).toLocaleTimeString()}</span>}
        {data.finished_at && <span className="muted">Finished {new Date(data.finished_at).toLocaleTimeString()}</span>}
      </div>
      {data.error && (
        <pre style={{ background: "var(--panel-2)", padding: 12, marginTop: 12, fontSize: 12, overflow: "auto" }}>
          {data.error}
        </pre>
      )}
    </div>
  );
}
