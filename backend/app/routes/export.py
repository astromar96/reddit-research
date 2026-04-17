import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.crud import load_corpus
from app.db import get_db
from app.models import Research, Synthesis
from app.schemas import SynthesisOut, SynthesizeRequest
from app.synth import synthesize


router = APIRouter(prefix="/api/research", tags=["export"])


def _slug(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return s or "research"


@router.post("/{research_id}/synthesize", response_model=SynthesisOut)
def run_synthesis(
    research_id: int,
    payload: SynthesizeRequest,
    db: Session = Depends(get_db),
) -> SynthesisOut:
    r = db.get(Research, research_id)
    if not r:
        raise HTTPException(404, "Research not found")
    posts, comments_by_post = load_corpus(db, research_id)
    if not posts:
        raise HTTPException(400, "No posts collected yet. Run a scrape first.")

    try:
        result = synthesize(r.topic, posts, comments_by_post, model=payload.model)
    except RuntimeError as e:
        raise HTTPException(500, str(e)) from e

    row = Synthesis(
        research_id=research_id,
        model=result.model,
        markdown=result.markdown,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        cached_input_tokens=result.cached_input_tokens,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    out_path = settings.exports_dir / f"{_slug(r.topic)}-{row.id}.md"
    out_path.write_text(result.markdown, encoding="utf-8")

    return SynthesisOut.model_validate(row)


@router.get("/{research_id}/synthesis/latest", response_model=SynthesisOut)
def latest_synthesis(research_id: int, db: Session = Depends(get_db)) -> SynthesisOut:
    row = db.scalar(
        select(Synthesis).where(Synthesis.research_id == research_id).order_by(Synthesis.id.desc()).limit(1)
    )
    if not row:
        raise HTTPException(404, "No synthesis yet")
    return SynthesisOut.model_validate(row)


@router.get("/{research_id}/export")
def export_markdown(research_id: int, db: Session = Depends(get_db)) -> Response:
    r = db.get(Research, research_id)
    if not r:
        raise HTTPException(404, "Research not found")
    row = db.scalar(
        select(Synthesis).where(Synthesis.research_id == research_id).order_by(Synthesis.id.desc()).limit(1)
    )
    if not row:
        raise HTTPException(404, "No synthesis yet")
    filename = f"{_slug(r.topic)}.md"
    return Response(
        content=row.markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
