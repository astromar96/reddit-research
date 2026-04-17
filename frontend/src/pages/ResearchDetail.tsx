import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useParams } from "react-router-dom";

import { api } from "../api/client";
import JobProgress from "../components/JobProgress";

type Tab = "posts" | "comments";

export default function ResearchDetail() {
  const { id } = useParams();
  const researchId = Number(id);
  const navigate = useNavigate();
  const qc = useQueryClient();

  const research = useQuery({
    queryKey: ["research", researchId],
    queryFn: () => api.getResearch(researchId),
  });

  const jobs = useQuery({
    queryKey: ["jobs", researchId],
    queryFn: () => api.listJobs(researchId),
  });
  const activeJob = jobs.data?.find((j) => j.status === "queued" || j.status === "running");
  const latestJob = jobs.data?.[0];

  const [tab, setTab] = useState<Tab>("posts");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);

  const posts = useQuery({
    queryKey: ["posts", researchId, q, page],
    queryFn: () => api.listPosts(researchId, q, page),
    enabled: tab === "posts",
  });
  const comments = useQuery({
    queryKey: ["comments", researchId, q, page],
    queryFn: () => api.listComments(researchId, q, page),
    enabled: tab === "comments",
  });

  const startScrape = useMutation({
    mutationFn: () => api.startScrape(researchId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["jobs", researchId] });
      qc.invalidateQueries({ queryKey: ["research", researchId] });
    },
  });

  const synthesize = useMutation({
    mutationFn: () => api.synthesize(researchId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["research", researchId] });
      navigate(`/research/${researchId}/export`);
    },
  });

  if (research.isLoading) return <p className="muted">Loading…</p>;
  if (!research.data) return <p className="muted">Not found.</p>;
  const r = research.data;

  return (
    <>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 16 }}>
        <div>
          <Link to="/" className="muted">
            ← All research
          </Link>
          <h2 style={{ margin: "8px 0 0" }}>{r.topic}</h2>
        </div>
        <div className="row" style={{ flex: "0 0 auto" }}>
          <button
            className="secondary"
            disabled={!!activeJob || startScrape.isPending}
            onClick={() => startScrape.mutate()}
          >
            {activeJob ? `Scraping…` : "Start scrape"}
          </button>
          <button
            disabled={r.post_count === 0 || synthesize.isPending}
            onClick={() => synthesize.mutate()}
            title={r.post_count === 0 ? "Run a scrape first" : ""}
          >
            {synthesize.isPending ? "Synthesizing…" : "Generate study guide"}
          </button>
        </div>
      </div>

      <div className="panel">
        <h3>Configuration</h3>
        <div className="row">
          <div>
            <div className="muted" style={{ fontSize: 12 }}>Subreddits</div>
            <div>{r.subreddits.map((s) => <span key={s} className="pill">r/{s}</span>)}</div>
          </div>
          <div>
            <div className="muted" style={{ fontSize: 12 }}>Keywords</div>
            <div>{r.keywords.length ? r.keywords.map((k) => <span key={k} className="pill">{k}</span>) : <span className="muted">—</span>}</div>
          </div>
          <div>
            <div className="muted" style={{ fontSize: 12 }}>Users</div>
            <div>{r.usernames.length ? r.usernames.map((u) => <span key={u} className="pill">u/{u}</span>) : <span className="muted">—</span>}</div>
          </div>
          <div>
            <div className="muted" style={{ fontSize: 12 }}>Sort</div>
            <div>{r.sort}</div>
          </div>
          <div>
            <div className="muted" style={{ fontSize: 12 }}>Limits</div>
            <div>{r.max_posts_per_source} posts · {r.max_comments_per_post} comments</div>
          </div>
        </div>
      </div>

      {synthesize.error && (
        <div className="panel" style={{ borderColor: "var(--err)" }}>
          <strong>Synthesis failed:</strong> {(synthesize.error as Error).message}
        </div>
      )}

      <JobProgress
        researchId={researchId}
        jobId={activeJob?.id ?? latestJob?.id ?? null}
        onDone={() => {
          qc.invalidateQueries({ queryKey: ["jobs", researchId] });
          qc.invalidateQueries({ queryKey: ["research", researchId] });
          qc.invalidateQueries({ queryKey: ["posts", researchId] });
          qc.invalidateQueries({ queryKey: ["comments", researchId] });
        }}
      />

      <div className="panel">
        <div className="tabs">
          <button className={tab === "posts" ? "active" : ""} onClick={() => { setTab("posts"); setPage(1); }}>
            Posts ({r.post_count})
          </button>
          <button className={tab === "comments" ? "active" : ""} onClick={() => { setTab("comments"); setPage(1); }}>
            Comments ({r.comment_count})
          </button>
        </div>

        <input
          placeholder={`Search ${tab}…`}
          value={q}
          onChange={(e) => { setQ(e.target.value); setPage(1); }}
          style={{ width: "100%", marginBottom: 12 }}
        />

        {tab === "posts" && posts.data && (
          <>
            <table>
              <thead>
                <tr>
                  <th>Score</th>
                  <th>Sub</th>
                  <th>Title</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {posts.data.items.map((p) => (
                  <tr key={p.id}>
                    <td>{p.score}</td>
                    <td className="muted">r/{p.subreddit}</td>
                    <td>{p.title}</td>
                    <td style={{ textAlign: "right" }}>
                      <a href={p.permalink} target="_blank" rel="noreferrer">open</a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pager meta={posts.data.meta} onChange={setPage} />
          </>
        )}

        {tab === "comments" && comments.data && (
          <>
            <table>
              <thead>
                <tr>
                  <th>Score</th>
                  <th>Author</th>
                  <th>Body</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {comments.data.items.map((c) => (
                  <tr key={c.id}>
                    <td>{c.score}</td>
                    <td className="muted">u/{c.author}</td>
                    <td style={{ maxWidth: 600, whiteSpace: "pre-wrap" }}>
                      {c.body.length > 300 ? c.body.slice(0, 300) + "…" : c.body}
                    </td>
                    <td style={{ textAlign: "right" }}>
                      <a href={c.permalink} target="_blank" rel="noreferrer">open</a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pager meta={comments.data.meta} onChange={setPage} />
          </>
        )}
      </div>
    </>
  );
}

function Pager({
  meta,
  onChange,
}: {
  meta: { total: number; page: number; page_size: number };
  onChange: (p: number) => void;
}) {
  const pages = Math.max(1, Math.ceil(meta.total / meta.page_size));
  if (pages <= 1) return null;
  return (
    <div className="row" style={{ justifyContent: "center", marginTop: 12 }}>
      <button className="secondary" disabled={meta.page <= 1} onClick={() => onChange(meta.page - 1)}>
        ← Prev
      </button>
      <span className="muted">Page {meta.page} of {pages}</span>
      <button className="secondary" disabled={meta.page >= pages} onClick={() => onChange(meta.page + 1)}>
        Next →
      </button>
    </div>
  );
}
