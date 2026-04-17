from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Comment, Post, Research, ScrapeJob, Synthesis
from app.reddit_client import FetchedComment, FetchedPost


def upsert_post(db: Session, research_id: int, p: FetchedPost) -> Post:
    existing = db.scalar(
        select(Post).where(Post.research_id == research_id, Post.reddit_id == p.reddit_id)
    )
    if existing:
        existing.title = p.title
        existing.body = p.body
        existing.score = p.score
        existing.url = p.url
        existing.permalink = p.permalink
        return existing
    row = Post(
        research_id=research_id,
        reddit_id=p.reddit_id,
        subreddit=p.subreddit,
        title=p.title,
        body=p.body,
        author=p.author,
        score=p.score,
        url=p.url,
        permalink=p.permalink,
        created_utc=p.created_utc,
        source=p.source,
    )
    db.add(row)
    db.flush()
    return row


def upsert_comment(
    db: Session,
    research_id: int,
    c: FetchedComment,
    post_id_by_reddit_id: dict[str, int],
) -> Comment:
    existing = db.scalar(
        select(Comment).where(Comment.research_id == research_id, Comment.reddit_id == c.reddit_id)
    )
    post_id = post_id_by_reddit_id.get(c.post_reddit_id or "") if c.post_reddit_id else None
    if existing:
        existing.body = c.body
        existing.score = c.score
        if post_id and not existing.post_id:
            existing.post_id = post_id
        return existing
    row = Comment(
        research_id=research_id,
        post_id=post_id,
        reddit_id=c.reddit_id,
        body=c.body,
        author=c.author,
        score=c.score,
        parent_id=c.parent_id,
        permalink=c.permalink,
        created_utc=c.created_utc,
    )
    db.add(row)
    db.flush()
    return row


def research_summary(db: Session, r: Research) -> dict:
    post_count = db.scalar(select(func.count(Post.id)).where(Post.research_id == r.id)) or 0
    comment_count = db.scalar(select(func.count(Comment.id)).where(Comment.research_id == r.id)) or 0
    latest_job = db.scalar(
        select(ScrapeJob).where(ScrapeJob.research_id == r.id).order_by(ScrapeJob.id.desc()).limit(1)
    )
    latest_synth = db.scalar(
        select(Synthesis).where(Synthesis.research_id == r.id).order_by(Synthesis.id.desc()).limit(1)
    )
    return {
        "post_count": int(post_count),
        "comment_count": int(comment_count),
        "latest_job_status": latest_job.status if latest_job else None,
        "latest_synthesis_at": latest_synth.created_at if latest_synth else None,
    }


def load_corpus(db: Session, research_id: int) -> tuple[list[Post], dict[int, list[Comment]]]:
    posts = list(db.scalars(select(Post).where(Post.research_id == research_id)))
    comments = list(db.scalars(select(Comment).where(Comment.research_id == research_id)))
    by_post: dict[int, list[Comment]] = defaultdict(list)
    for c in comments:
        if c.post_id is not None:
            by_post[c.post_id].append(c)
    return posts, by_post
