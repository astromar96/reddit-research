import traceback

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.crud import upsert_comment, upsert_post
from app.db import SessionLocal, get_db
from app.models import Post, Research, ScrapeJob
from app.models import utcnow
from app.reddit_client import scrape_keyword, scrape_subreddit, scrape_user
from app.schemas import ScrapeJobOut


router = APIRouter(prefix="/api/research", tags=["scrape"])


def _run_scrape(job_id: int, research_id: int) -> None:
    db = SessionLocal()
    try:
        job = db.get(ScrapeJob, job_id)
        r = db.get(Research, research_id)
        if not job or not r:
            return
        job.status = "running"
        job.started_at = utcnow()
        db.commit()

        fetched_posts = []
        fetched_comments = []

        for sr in r.subreddits:
            p, c = scrape_subreddit(sr, r.sort, r.max_posts_per_source, r.max_comments_per_post)
            fetched_posts += p
            fetched_comments += c

        for kw in r.keywords:
            p, c = scrape_keyword(kw, r.subreddits, r.max_posts_per_source, r.max_comments_per_post)
            fetched_posts += p
            fetched_comments += c

        for u in r.usernames:
            p, c = scrape_user(u, r.max_posts_per_source, r.max_posts_per_source)
            fetched_posts += p
            fetched_comments += c

        for fp in fetched_posts:
            upsert_post(db, r.id, fp)

        post_id_by_reddit = {
            row.reddit_id: row.id
            for row in db.scalars(select(Post).where(Post.research_id == r.id))
        }
        for fc in fetched_comments:
            upsert_comment(db, r.id, fc, post_id_by_reddit)

        job.items_fetched = len(fetched_posts) + len(fetched_comments)
        job.status = "done"
        job.finished_at = utcnow()
        db.commit()
    except Exception as e:  # noqa: BLE001 - surface to job row for UI
        db.rollback()
        job = db.get(ScrapeJob, job_id)
        if job:
            job.status = "failed"
            job.error = f"{e}\n{traceback.format_exc()}"
            job.finished_at = utcnow()
            db.commit()
    finally:
        db.close()


@router.post("/{research_id}/scrape", response_model=ScrapeJobOut)
def start_scrape(
    research_id: int,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
) -> ScrapeJobOut:
    r = db.get(Research, research_id)
    if not r:
        raise HTTPException(404, "Research not found")
    if not (r.subreddits or r.keywords or r.usernames):
        raise HTTPException(400, "Add at least one subreddit, keyword, or username first")

    active = db.scalar(
        select(ScrapeJob)
        .where(ScrapeJob.research_id == research_id, ScrapeJob.status.in_(["queued", "running"]))
        .order_by(ScrapeJob.id.desc())
    )
    if active:
        return ScrapeJobOut.model_validate(active)

    job = ScrapeJob(research_id=research_id, status="queued")
    db.add(job)
    db.commit()
    db.refresh(job)

    background.add_task(_run_scrape, job.id, research_id)
    return ScrapeJobOut.model_validate(job)


@router.get("/{research_id}/jobs/{job_id}", response_model=ScrapeJobOut)
def get_job(research_id: int, job_id: int, db: Session = Depends(get_db)) -> ScrapeJobOut:
    job = db.get(ScrapeJob, job_id)
    if not job or job.research_id != research_id:
        raise HTTPException(404, "Job not found")
    return ScrapeJobOut.model_validate(job)


@router.get("/{research_id}/jobs", response_model=list[ScrapeJobOut])
def list_jobs(research_id: int, db: Session = Depends(get_db)) -> list[ScrapeJobOut]:
    rows = list(
        db.scalars(
            select(ScrapeJob)
            .where(ScrapeJob.research_id == research_id)
            .order_by(ScrapeJob.id.desc())
        )
    )
    return [ScrapeJobOut.model_validate(r) for r in rows]
