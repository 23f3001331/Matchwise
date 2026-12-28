import hashlib
import uuid

import chromadb
import numpy as np
import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from sklearn.feature_extraction.text import TfidfVectorizer

from app.config import Settings
from app.main import create_app
from app.services.container import Services
from app.services.rag import LCEmbeddings
from app.services.skills import SkillExtractor
from app.services.store import ChromaJobStore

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
            raise RuntimeError("provider down")
        self.calls.append(prompt_value.to_messages())  # [SystemMessage, HumanMessage]
        return AIMessage(content="Add AWS and Docker.")


class FakeClassifier:
    def predict(self, text):
        return "INFORMATION-TECHNOLOGY"


@pytest.fixture
def store():
    emb = FakeEmbedder()
    s = ChromaJobStore(chromadb.EphemeralClient(), collection=f"jobs_{uuid.uuid4().hex}")
    docs = [
        "python sql data analyst dashboards reporting",
        "registered nurse patient care hospital",
        "java backend engineer spring microservices",
    ]
    s.add_jobs(
        ids=["0", "1", "2"],
        embeddings=emb.encode(docs),
        documents=docs,
        metadatas=[
            {"title": t, "category": c}
            for t, c in [("Data Analyst", "DATA"), ("Nurse", "HEALTH"), ("Java Dev", "IT")]
        ],
    )
    yield s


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
    vs = store.as_vectorstore(LCEmbeddings(FakeEmbedder()))
    return Services(
        FakeEmbedder(), tfidf, skills, store, llm=FakeLLM(), classifier=FakeClassifier(), vectorstore=vs
    )


@pytest.fixture
def client(services):
    app = create_app(
        Settings(api_keys=f"{API_KEY},old-key", jwt_secret=JWT_SECRET, database_url="sqlite://"), services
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
    app = create_app(Settings(api_keys=API_KEY, jwt_secret=JWT_SECRET, database_url="sqlite://"), services)
    with TestClient(app) as c:
        yield c
