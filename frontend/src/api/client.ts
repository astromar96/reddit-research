export type Research = {
  id: number;
  topic: string;
  subreddits: string[];
  keywords: string[];
  usernames: string[];
  sort: "hot" | "top" | "new";
  max_posts_per_source: number;
  max_comments_per_post: number;
  created_at: string;
  post_count: number;
  comment_count: number;
  latest_job_status: string | null;
  latest_synthesis_at: string | null;
};

export type ResearchInput = {
  topic: string;
  subreddits: string[];
  keywords: string[];
  usernames: string[];
  sort: "hot" | "top" | "new";
  max_posts_per_source: number;
  max_comments_per_post: number;
};

export type ScrapeJob = {
  id: number;
  research_id: number;
  status: "queued" | "running" | "done" | "failed";
  started_at: string | null;
  finished_at: string | null;
  items_fetched: number;
  error: string;
};

export type Post = {
  id: number;
  reddit_id: string;
  subreddit: string;
  title: string;
  body: string;
  author: string;
  score: number;
  url: string;
  permalink: string;
  created_utc: number;
  source: string;
};

export type CommentRow = {
  id: number;
  reddit_id: string;
  post_id: number | null;
  body: string;
  author: string;
  score: number;
  permalink: string;
  created_utc: number;
};

export type Synthesis = {
  id: number;
  research_id: number;
  model: string;
  markdown: string;
  input_tokens: number;
  output_tokens: number;
  cached_input_tokens: number;
  created_at: string;
};

export type PostsPage = { items: Post[]; meta: { total: number; page: number; page_size: number } };
export type CommentsPage = { items: CommentRow[]; meta: { total: number; page: number; page_size: number } };

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `${res.status} ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  listResearch: () => fetch("/api/research").then(json<Research[]>),
  getResearch: (id: number) => fetch(`/api/research/${id}`).then(json<Research>),
  createResearch: (body: ResearchInput) =>
    fetch("/api/research", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(json<Research>),
  deleteResearch: (id: number) =>
    fetch(`/api/research/${id}`, { method: "DELETE" }).then((r) => {
      if (!r.ok) throw new Error("Delete failed");
    }),
  startScrape: (id: number) =>
    fetch(`/api/research/${id}/scrape`, { method: "POST" }).then(json<ScrapeJob>),
  getJob: (researchId: number, jobId: number) =>
    fetch(`/api/research/${researchId}/jobs/${jobId}`).then(json<ScrapeJob>),
  listJobs: (id: number) => fetch(`/api/research/${id}/jobs`).then(json<ScrapeJob[]>),
  listPosts: (id: number, q: string, page: number) =>
    fetch(
      `/api/research/${id}/posts?${new URLSearchParams({ q, page: String(page), page_size: "25" })}`,
    ).then(json<PostsPage>),
  listComments: (id: number, q: string, page: number) =>
    fetch(
      `/api/research/${id}/comments?${new URLSearchParams({ q, page: String(page), page_size: "50" })}`,
    ).then(json<CommentsPage>),
  synthesize: (id: number, model?: string) =>
    fetch(`/api/research/${id}/synthesize`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model }),
    }).then(json<Synthesis>),
  latestSynthesis: (id: number) =>
    fetch(`/api/research/${id}/synthesis/latest`).then(json<Synthesis>),
  exportUrl: (id: number) => `/api/research/${id}/export`,
};
