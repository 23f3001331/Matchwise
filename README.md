# MatchWise

**AI-powered resume ↔ job matching.** Paste a resume and a job description and get a match score, the skills you have and the skills you're missing, a predicted role category for your resume, and an AI coach that answers questions using your documents plus similar real job postings (RAG).

> _Add 2–3 screenshots here: the results dashboard, the AI coach answering with sources, and `/docs`._

## What it does
| Feature | How it works |
|---|---|
| **Match score** | Two signals side by side: sentence-embedding cosine (`BAAI/bge-small-en-v1.5`) and TF-IDF cosine |
| **Skill gap** | Whole-word matching against a curated ~110-term vocabulary built from O\*NET + frequency analysis of real postings |
| **Role prediction** | TF-IDF → XGBoost + SMOTE classifier over 24 resume categories |
| **AI coach (RAG)** | LangChain chain: retrieve similar postings from Chroma → prompt → Llama-3.1-8B (Hugging Face Inference Providers) → answer with sources |
| **Accounts & history** | JWT login (Argon2id), per-user resumes and analysis history |

## Architecture
```
Vue 3 (Vite) ──HTTP/JSON──►  FastAPI  ──►  Chroma   (vector DB: job-posting embeddings)
   :5173 / :8080              :8000   ──►  SQLite   (users, resumes, history)
                                      ──►  LangChain ─► Hugging Face LLM  (only for /ask)
```
Three containers in `docker-compose.yml`: `web` (nginx + built Vue app), `api` (FastAPI), `chroma`.

## Quick start
```bash
cp .env.example .env     # set API_KEY, JWT_SECRET (>=32 chars), HF_TOKEN
docker compose up --build
# app: http://localhost:8080      API docs: http://localhost:8000/docs
```
The API loads trained artifacts from `ml/` (`*.pkl`, `skills_vocab.json`) and fills Chroma on first start from
`ml/data/` (full data, git-ignored) or, if absent, from the small committed demo set in `ml/sample/`.
Generate that sample from your own full data with `cd backend && python -m scripts.make_sample`.

**Without Docker**
```bash
cd backend && uv venv && uv pip install -r pyproject.toml --extra ml --extra dev
cp .env.example .env && uvicorn app.main:create_app --factory --reload
cd frontend && cp .env.example .env && npm install && npm run dev
```

## API (see `/docs` for the interactive version)
| Endpoint | Auth | |
|---|---|---|
| `POST /auth/register` · `POST /auth/login` · `GET /auth/me` | – / – / JWT | accounts |
| `POST /resumes` · `GET /resumes` · `DELETE /resumes/{id}` | JWT | saved resumes + predicted category |
| `POST /analyses` · `GET /analyses` · `GET /analyses/{id}` | JWT | run + save a match; paginated history |
| `POST /match` · `POST /skill-gap` · `POST /ask` | API key **or** JWT | stateless inference + RAG |
| `GET /health` | public | status, indexed postings, LLM configured |

## Results (from the notebooks)
- **Data:** 2,484 resumes (24 categories, imbalanced 22–120 per class) · ~10,871 job postings (≤600 per category).
- **Matching:** embeddings give higher, more confident scores than TF-IDF (≈0.73–0.75 vs 0.26–0.28 on a test resume) but show some semantic drift toward generic "professional" vocabulary; TF-IDF is more conservative and category-consistent. Both are shown.
- **Classification:** XGBoost baseline 74.6% → **77.9%** with SMOTE (macro-F1 0.70 → 0.75). A fine-tuned DistilBERT reached 82.9% overall but scored F1 = 0.00 on the two scarcest classes (AUTOMOBILE, BPO), where SMOTE-XGBoost still managed 0.40–0.50, so the classical model is the one deployed.

## Engineering notes
- **Tests:** 73 pytest tests (auth, ownership isolation, bad inputs, RAG failure modes, ingestion). The ML stack is injected, so tests run in ~10 s with no model download. CI runs `ruff` + `pytest` on every push.
- **Security:** fail-closed config (no keys → refuses to start), constant-time key comparison, Argon2id, other users' data returns 404, prompt-injection fencing in the RAG prompt, no secrets in git (history scanned).
- **Why FastAPI over the earlier Flask + Gradio Space:** one deployable service, typed request/response models, automatic OpenAPI docs, and free tiers of Hugging Face Spaces changed under the project (Docker SDK paid, ZeroGPU only), so the inference now ships in the project's own container.

## Known limitations
- Skill vocabulary is ~110 terms; it misses skills outside it and needed manual cleaning of noisy terms.
- Texts are truncated at the embedding model's 512-token window.
- SQLite + `create_all` (no migrations); no rate limiting or refresh tokens yet.
- The AI coach's quality depends on the hosted LLM; answers are grounded in provided text but not formally evaluated.

See `ROADMAP.md` for what's next.
