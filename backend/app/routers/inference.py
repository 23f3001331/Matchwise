from fastapi import APIRouter

from app.deps import Svc
from app.schemas import MatchRequest, MatchResponse, SkillGapRequest, SkillGapResponse
from app.services.analysis import analyze

router = APIRouter(tags=["inference"])

# Plain `def` handlers: FastAPI runs them in a threadpool, so CPU-bound
# encoding does not block the event loop.


@router.post("/match", response_model=MatchResponse)
def match(body: MatchRequest, svc: Svc):
    return analyze(svc, body.resume_text, body.jd_text)


@router.post("/skill-gap", response_model=SkillGapResponse)
def skill_gap(body: SkillGapRequest, svc: Svc):
    return SkillGapResponse(**svc.skills.gap(body.resume_text, body.jd_text))
