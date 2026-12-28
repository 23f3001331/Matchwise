from fastapi import APIRouter

from app.deps import Svc
from app.schemas import HealthResponse

router = APIRouter(tags=["ops"])


@router.get("/health", response_model=HealthResponse)  # public: used by Docker healthcheck
def health(svc: Svc):
    return HealthResponse(status="ok", indexed_jobs=svc.store.count(), llm_configured=svc.llm is not None)
