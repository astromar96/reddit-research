import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api, ResearchInput } from "../api/client";
import TagInput from "../components/TagInput";

const empty: ResearchInput = {
  topic: "",
  subreddits: [],
  keywords: [],
  usernames: [],
  sort: "top",
  max_posts_per_source: 50,
  max_comments_per_post: 20,
};

export default function ResearchList() {
  const qc = useQueryClient();
  const list = useQuery({ queryKey: ["research"], queryFn: api.listResearch });
  const [showForm, setShowForm] = useState(false);
  const [draft, setDraft] = useState<ResearchInput>(empty);

  const create = useMutation({
    mutationFn: api.createResearch,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["research"] });
      setDraft(empty);
      setShowForm(false);
    },
  });
  const del = useMutation({
    mutationFn: api.deleteResearch,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["research"] }),
  });

  return (
    <>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>Your research projects</h2>
        <button onClick={() => setShowForm((v) => !v)}>{showForm ? "Cancel" : "New research"}</button>
      </div>

      {showForm && (
        <div className="panel">
          <h2>New research project</h2>
          <div>
            <label>Topic</label>
            <input
              style={{ width: "100%" }}
              value={draft.topic}
              onChange={(e) => setDraft({ ...draft, topic: e.target.value })}
              placeholder="e.g., code review skills"
            />
          </div>
          <div style={{ marginTop: 12 }}>
            <label>Subreddits</label>
            <TagInput
              value={draft.subreddits}
              onChange={(subreddits) => setDraft({ ...draft, subreddits })}
              placeholder="e.g., ExperiencedDevs (press Enter)"
            />
          </div>
          <div style={{ marginTop: 12 }}>
            <label>Keywords (searched within the subreddits above, or r/all if none)</label>
            <TagInput
              value={draft.keywords}
              onChange={(keywords) => setDraft({ ...draft, keywords })}
              placeholder='e.g., "code review"'
            />
          </div>
          <div style={{ marginTop: 12 }}>
            <label>Usernames (optional)</label>
            <TagInput
              value={draft.usernames}
              onChange={(usernames) => setDraft({ ...draft, usernames })}
              placeholder="e.g., spez"
            />
          </div>
          <div className="grid-2" style={{ marginTop: 12 }}>
            <div>
              <label>Sort</label>
              <select
                value={draft.sort}
                onChange={(e) => setDraft({ ...draft, sort: e.target.value as ResearchInput["sort"] })}
                style={{ width: "100%" }}
              >
                <option value="top">top</option>
                <option value="hot">hot</option>
                <option value="new">new</option>
              </select>
            </div>
            <div>
              <label>Max posts per source</label>
              <input
                type="number"
                min={1}
                max={500}
                value={draft.max_posts_per_source}
                onChange={(e) => setDraft({ ...draft, max_posts_per_source: Number(e.target.value) })}
                style={{ width: "100%" }}
              />
            </div>
            <div>
              <label>Max comments per post</label>
              <input
                type="number"
                min={0}
                max={200}
                value={draft.max_comments_per_post}
                onChange={(e) => setDraft({ ...draft, max_comments_per_post: Number(e.target.value) })}
                style={{ width: "100%" }}
              />
            </div>
          </div>
          <div className="row" style={{ justifyContent: "flex-end", marginTop: 16 }}>
            <button
              disabled={!draft.topic.trim() || create.isPending}
              onClick={() => create.mutate(draft)}
            >
              {create.isPending ? "Creating…" : "Create"}
            </button>
          </div>
          {create.error && <p style={{ color: "var(--err)" }}>{(create.error as Error).message}</p>}
        </div>
      )}

      <div className="panel">
        {list.isLoading && <p className="muted">Loading…</p>}
        {list.data && list.data.length === 0 && <p className="muted">No research projects yet.</p>}
        {list.data && list.data.length > 0 && (
          <table>
            <thead>
              <tr>
                <th>Topic</th>
                <th>Sources</th>
                <th>Items</th>
                <th>Last run</th>
                <th>Synthesis</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {list.data.map((r) => (
                <tr key={r.id}>
                  <td>
                    <Link to={`/research/${r.id}`}>{r.topic}</Link>
                  </td>
                  <td className="muted">
                    {r.subreddits.length} subs · {r.keywords.length} kw · {r.usernames.length} users
                  </td>
                  <td>
                    {r.post_count} posts / {r.comment_count} comments
                  </td>
                  <td>
                    {r.latest_job_status ? <span className="pill">{r.latest_job_status}</span> : <span className="muted">—</span>}
                  </td>
                  <td>
                    {r.latest_synthesis_at ? (
                      <Link to={`/research/${r.id}/export`}>{new Date(r.latest_synthesis_at).toLocaleDateString()}</Link>
                    ) : (
                      <span className="muted">—</span>
                    )}
                  </td>
                  <td style={{ textAlign: "right" }}>
                    <button
                      className="ghost"
                      onClick={() => {
                        if (confirm(`Delete "${r.topic}"?`)) del.mutate(r.id);
                      }}
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
