import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.db import Base, make_engine, make_session_factory
from app.routers import analyses, ask, auth, health, inference, resumes
from app.security import require_caller
from app.services.container import Services, build_services

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app(settings: Settings | None = None, services: Services | None = None) -> FastAPI:
    """App factory. Tests pass fake `services`; production builds real ones in lifespan."""
    settings = settings or get_settings()
    if not settings.key_set:  # fail closed: never start with auth unconfigured
        raise RuntimeError("API_KEYS is empty. Set at least one key in the environment / .env")
    if len(settings.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 characters")

    engine = make_engine(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        Base.metadata.create_all(engine)
        if getattr(app.state, "services", None) is None:
            app.state.services = build_services(settings)
        yield
        engine.dispose()

    app = FastAPI(
        title="MatchWise API",
        version="2.0.0",
        description="Resume <-> job matching, skill gaps and RAG Q&A over job postings.",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.services = services
    app.state.session_factory = make_session_factory(engine)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    caller = [Depends(require_caller)]
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(resumes.router)
    app.include_router(analyses.router)
    app.include_router(inference.router, dependencies=caller)
    app.include_router(ask.router, dependencies=caller)
    return app
