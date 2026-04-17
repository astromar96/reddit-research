from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.crud import research_summary
from app.db import get_db
from app.models import Research
from app.schemas import ResearchCreate, ResearchOut, ResearchUpdate


router = APIRouter(prefix="/api/research", tags=["research"])


def _to_out(db: Session, r: Research) -> ResearchOut:
    return ResearchOut(
        id=r.id,
        topic=r.topic,
        subreddits=r.subreddits,
        keywords=r.keywords,
        usernames=r.usernames,
        sort=r.sort,
        max_posts_per_source=r.max_posts_per_source,
        max_comments_per_post=r.max_comments_per_post,
        created_at=r.created_at,
        **research_summary(db, r),
    )


@router.post("", response_model=ResearchOut)
def create_research(payload: ResearchCreate, db: Session = Depends(get_db)) -> ResearchOut:
    r = Research(**payload.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    return _to_out(db, r)


@router.get("", response_model=list[ResearchOut])
def list_research(db: Session = Depends(get_db)) -> list[ResearchOut]:
    rows = list(db.scalars(select(Research).order_by(Research.created_at.desc())))
    return [_to_out(db, r) for r in rows]


@router.get("/{research_id}", response_model=ResearchOut)
def get_research(research_id: int, db: Session = Depends(get_db)) -> ResearchOut:
    r = db.get(Research, research_id)
    if not r:
        raise HTTPException(404, "Research not found")
    return _to_out(db, r)


@router.patch("/{research_id}", response_model=ResearchOut)
def update_research(research_id: int, payload: ResearchUpdate, db: Session = Depends(get_db)) -> ResearchOut:
    r = db.get(Research, research_id)
    if not r:
        raise HTTPException(404, "Research not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(r, field, value)
    db.commit()
    db.refresh(r)
    return _to_out(db, r)


@router.delete("/{research_id}", status_code=204)
def delete_research(research_id: int, db: Session = Depends(get_db)) -> None:
    r = db.get(Research, research_id)
    if not r:
        raise HTTPException(404, "Research not found")
    db.delete(r)
    db.commit()
