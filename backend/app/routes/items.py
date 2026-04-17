from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Comment, Post, Research
from app.schemas import CommentOut, CommentsPage, PageMeta, PostOut, PostsPage


router = APIRouter(prefix="/api/research", tags=["items"])


def _ensure_research(db: Session, research_id: int) -> None:
    if not db.get(Research, research_id):
        raise HTTPException(404, "Research not found")


@router.get("/{research_id}/posts", response_model=PostsPage)
def list_posts(
    research_id: int,
    q: str | None = Query(default=None),
    subreddit: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
) -> PostsPage:
    _ensure_research(db, research_id)
    stmt = select(Post).where(Post.research_id == research_id)
    count_stmt = select(func.count(Post.id)).where(Post.research_id == research_id)
    if subreddit:
        stmt = stmt.where(Post.subreddit == subreddit)
        count_stmt = count_stmt.where(Post.subreddit == subreddit)
    if q:
        needle = f"%{q}%"
        condition = or_(Post.title.ilike(needle), Post.body.ilike(needle))
        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)
    total = db.scalar(count_stmt) or 0
    rows = list(
        db.scalars(
            stmt.order_by(Post.score.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    )
    return PostsPage(
        items=[PostOut.model_validate(r) for r in rows],
        meta=PageMeta(total=int(total), page=page, page_size=page_size),
    )


@router.get("/{research_id}/comments", response_model=CommentsPage)
def list_comments(
    research_id: int,
    q: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> CommentsPage:
    _ensure_research(db, research_id)
    stmt = select(Comment).where(Comment.research_id == research_id)
    count_stmt = select(func.count(Comment.id)).where(Comment.research_id == research_id)
    if q:
        needle = f"%{q}%"
        stmt = stmt.where(Comment.body.ilike(needle))
        count_stmt = count_stmt.where(Comment.body.ilike(needle))
    total = db.scalar(count_stmt) or 0
    rows = list(
        db.scalars(
            stmt.order_by(Comment.score.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    )
    return CommentsPage(
        items=[CommentOut.model_validate(r) for r in rows],
        meta=PageMeta(total=int(total), page=page, page_size=page_size),
    )
