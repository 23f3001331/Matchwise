import logging
from contextlib import asynccontextmanager

import openai
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.db import Base, make_engine, make_session_factory
from app.routers import analyses, ask, auth, extract, health, inference, llm, resumes
from app.security import require_caller
from app.services.container import Services, build_services
from app.services.crypto import Vault
from app.services.embedding import EmbeddingUnavailable
from app.services.limits import rate_limit
from app.services.llm_errors import explain

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app(settings: Settings | None = None, services: Services | None = None) -> FastAPI:
    """App factory. Tests pass fake `services`; production builds real ones in lifespan."""
    settings = settings or get_settings()
    if not settings.key_set:  # fail closed: never start with auth unconfigured
        raise RuntimeError("API_KEYS is empty. Set at least one key in the environment / .env")
    if len(settings.jwt_secret) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 characters")

    vault = None
    if settings.secrets_key:
        try:
            vault = Vault(settings.secrets_key)
        except ValueError as exc:
            raise RuntimeError(
                "SECRETS_KEY is not a valid Fernet key (generate one with Vault.generate_key())"
            ) from exc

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
    app.state.vault = vault
    app.state.session_factory = make_session_factory(engine)

    app.middleware("http")(rate_limit)  # added before CORS, so 429 replies keep CORS headers

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(EmbeddingUnavailable)
    def no_embeddings(request: Request, exc: EmbeddingUnavailable):
        return JSONResponse({"detail": str(exc)}, status_code=503)

    @app.exception_handler(openai.APIError)
    def provider_error(request: Request, exc: openai.APIError):
        return JSONResponse({"detail": explain(exc, own_key=False)}, status_code=502)

    caller = [Depends(require_caller)]
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(resumes.router)
    app.include_router(analyses.router)
    app.include_router(llm.router)
    app.include_router(inference.router, dependencies=caller)
    app.include_router(extract.router, dependencies=caller)
    app.include_router(ask.router, dependencies=caller)
    return app
