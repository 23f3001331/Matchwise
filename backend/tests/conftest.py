import hashlib

import numpy as np
import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from sklearn.feature_extraction.text import TfidfVectorizer

from app.config import Settings
from app.main import create_app
from app.services.container import Services
from app.services.skills import SkillExtractor
from app.services.store import JobStore

API_KEY = "test-key"
JWT_SECRET = "s" * 40
RESUME = "Data analyst with 4 years of experience using Python, SQL and Excel to build Tableau dashboards for sales teams."
JD = "We need an analyst skilled in Python, SQL, AWS and Docker, with strong communication and project management experience."


class FakeEmbedder:
    """Deterministic bag-of-words hash embedding: similar texts -> similar vectors."""

    dim = 64

    def encode(self, texts):
        out = np.zeros((len(texts), self.dim))
        for i, t in enumerate(texts):
            for w in t.lower().split():
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.where(norms == 0, 1, norms)


class FakeLLM:
    """Stands in for the chat model. LangChain coerces any callable into a Runnable."""

    def __init__(self, fail=False):
        self.fail, self.calls = fail, []

    def __call__(self, prompt_value):
        if self.fail:
            raise self.fail if isinstance(self.fail, Exception) else RuntimeError("provider down")
        self.calls.append(prompt_value.to_messages())  # [SystemMessage, HumanMessage]
        return AIMessage(content="Add AWS and Docker.")


class FakeClassifier:
    def predict(self, text):
        return "INFORMATION-TECHNOLOGY"


@pytest.fixture
def store():
    emb = FakeEmbedder()
    jobs = [
        {"title": t, "category": c, "text": d}
        for t, c, d in [
            ("Data Analyst", "DATA", "python sql data analyst dashboards reporting"),
            ("Nurse", "HEALTH", "registered nurse patient care hospital"),
            ("Java Dev", "IT", "java backend engineer spring microservices"),
        ]
    ]
    return JobStore(jobs, emb.encode([j["text"] for j in jobs]), emb)


@pytest.fixture
def services(store):
    tfidf = TfidfVectorizer(stop_words="english").fit([RESUME, JD, "nurse patient care", "java spring"])
    skills = SkillExtractor(
        [
            "python",
            "sql",
            "excel",
            "aws",
            "docker",
            "java",
            "javascript",
            "tableau",
            "communication",
            "project management",
        ]
    )
    return Services(
        FakeEmbedder(), tfidf, skills, store, llm=FakeLLM(), classifier=FakeClassifier(), vectorstore=store
    )


@pytest.fixture
def client(services):
    app = create_app(
        Settings(
            _env_file=None, api_keys=f"{API_KEY},old-key", jwt_secret=JWT_SECRET, database_url="sqlite://"
        ),
        services,
    )
    with TestClient(app) as c:
        c.headers.update({"X-API-Key": API_KEY})
        yield c


def register_and_login(client, email="a@example.com", password="password123") -> dict:
    """Returns an Authorization header for a freshly registered user."""
    assert client.post("/auth/register", json={"email": email, "password": password}).status_code == 201
    token = client.post("/auth/login", json={"email": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def anon(services):
    """Client with NO default credentials (for JWT / auth tests)."""
    app = create_app(
        Settings(_env_file=None, api_keys=API_KEY, jwt_secret=JWT_SECRET, database_url="sqlite://"), services
    )
    with TestClient(app) as c:
        yield c


ENV_VARS = (
    "API_KEYS",
    "JWT_SECRET",
    "SECRETS_KEY",
    "ALLOW_CUSTOM_LLM_URL",
    "SERVER_LLM_FALLBACK",
    "ASK_DAILY_LIMIT_PER_USER",
    "ASK_DAILY_LIMIT_TOTAL",
    "LLM_API_KEY",
    "GEMINI_API_KEY",
    "GEMINI_MODEL",
    "OPENROUTER_API_KEY",
    "OPENROUTER_MODEL",
    "HF_TOKEN",
    "LLM_BASE_URL",
    "LLM_MODEL",
    "LLM_MAX_TOKENS",
    "LLM_REASONING_EFFORT",
    "DATABASE_URL",
)


@pytest.fixture(autouse=True)
def _isolate_from_real_environment(monkeypatch):
    """Tests must behave the same on every machine, whatever keys the developer has in the shell or .env."""
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)


class FakeFactory:
    """Stands in for make_chat_model: records how a user's own model was configured."""

    def __init__(self):
        self.calls, self.llm = [], FakeLLM()

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        return self.llm


@pytest.fixture
def make_client(services):
    """make_client(**settings) -> a logged-out TestClient for an app with those settings."""
    from contextlib import ExitStack

    stack = ExitStack()

    def _make(**overrides):
        base = {"api_keys": API_KEY, "jwt_secret": JWT_SECRET, "database_url": "sqlite://"}
        app = create_app(Settings(_env_file=None, **(base | overrides)), services)
        return stack.enter_context(TestClient(app))

    yield _make
    stack.close()
