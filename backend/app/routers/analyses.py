from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app.deps import DB, CurrentUser, Svc
from app.models import Analysis, Resume
from app.schemas import AnalysisCreate, AnalysisOut
from app.services.analysis import analyze

router = APIRouter(prefix="/analyses", tags=["history"])


@router.post("", response_model=AnalysisOut, status_code=201)
def create_analysis(body: AnalysisCreate, user: CurrentUser, db: DB, svc: Svc):
    resume = db.get(Resume, body.resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(404, "Resume not found")
    result = analyze(svc, resume.text, body.jd_text)
    row = Analysis(
        user_id=user.id,
        resume_id=resume.id,
        jd_title=body.jd_title,
        jd_text=body.jd_text,
        embedding_score=result.embedding_score,
        tfidf_score=result.tfidf_score,
        matched_skills=result.matched_skills,
        missing_skills=result.missing_skills,
    )
    db.add(row)
    db.commit()
    return row


@router.get("", response_model=list[AnalysisOut])
def list_analyses(
    user: CurrentUser,
    db: DB,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    q = (
        select(Analysis)
        .where(Analysis.user_id == user.id)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return db.scalars(q).all()


@router.get("/{analysis_id}", response_model=AnalysisOut)
def get_analysis(analysis_id: int, user: CurrentUser, db: DB):
    row = db.get(Analysis, analysis_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(404, "Analysis not found")
    return row
