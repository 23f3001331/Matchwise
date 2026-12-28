from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select

from app.deps import DB, CurrentUser, Svc
from app.models import Resume
from app.schemas import ResumeCreate, ResumeOut

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("", response_model=ResumeOut, status_code=201)
def create_resume(body: ResumeCreate, user: CurrentUser, db: DB, svc: Svc):
    category = svc.classifier.predict(body.text) if svc.classifier else None
    resume = Resume(user_id=user.id, text=body.text, label=body.label, predicted_category=category)
    db.add(resume)
    db.commit()
    return resume


@router.get("", response_model=list[ResumeOut])
def list_resumes(user: CurrentUser, db: DB):
    q = select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc())
    return db.scalars(q).all()


@router.delete("/{resume_id}", status_code=204)
def delete_resume(resume_id: int, user: CurrentUser, db: DB):
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:  # 404 (not 403): don't reveal other users' IDs
        raise HTTPException(404, "Resume not found")
    db.delete(resume)
    db.commit()
    return Response(status_code=204)
