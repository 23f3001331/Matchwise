# MatchWise

**AI-powered resume ↔ job matching.** Paste a resume and a job description and get a match score, the skills you have and the skills you're missing, a predicted role category for your resume, and an AI coach that answers questions using your documents plus similar real job postings (RAG).

> _Add 2–3 screenshots here: the results dashboard, the AI coach answering with sources, and `/docs`._

## What it does
| Feature | How it works |
|---|---|
| **Match score** | Two signals side by side: Gemini embedding cosine (`gemini-embedding-001`) and TF-IDF cosine |
| **Skill gap** | Whole-word matching against a curated ~110-term vocabulary built from O\*NET + frequency analysis of real postings |
| **Role prediction** | TF-IDF → XGBoost + SMOTE classifier over 24 resume categories |
| **AI coach (RAG)** | LangChain chain: retrieve similar postings (in-memory vector search) → prompt → Gemini (OpenRouter optional backup) → answer with sources |
| **Accounts & history** | JWT login (Argon2id), per-user resumes and analysis history |

## Architecture
```
Vue 3 (Vercel) ──HTTP/JSON──►  FastAPI (Vercel)  ──►  Neon Postgres  (users, resumes, history)
                                                 ──►  Gemini API     (embeddings + coach)
                                                 ──►  backend/model  (classifier, skills, job vectors)
```

## Run locally
```bash
cd backend && uv pip install -r pyproject.toml --extra dev
cp .env.example .env               # set API_KEYS, JWT_SECRET, GEMINI_API_KEY
python -m scripts.build_model      # once: builds backend/model/ from ../ml
uvicorn app.main:create_app --factory --reload
cd ../frontend && npm install && npm run dev
```
Resume and job text is sent to the Gemini API for matching and coaching.

## How users get AI: no keys to paste
Users just sign up and log in. The AI coach is answered by **one server-side key** that you set in `.env`
(`GEMINI_API_KEY`); it never reaches the browser.

| Protection | Setting | Default |
|---|---|---|
| Coach questions per user per day (UTC) | `ASK_DAILY_LIMIT_PER_USER` | 20 |
| Coach questions for everyone per day | `ASK_DAILY_LIMIT_TOTAL` | 500 |
| Users may fall back to the server key | `SERVER_LLM_FALLBACK` | true |

Failed answers do not use up a user's quota; the header shows "N of 20 coach questions left today".
**Optional:** set `SECRETS_KEY` and a *Settings* tab appears where a user can save their own Groq, Hugging Face or
OpenRouter key (stored encrypted, never returned) to lift the limit. Custom URLs are off unless
`ALLOW_CUSTOM_LLM_URL=true`, because a user-supplied URL would let people make your server call arbitrary addresses.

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
- **Matching:** the app shows both embedding and TF-IDF scores. The notebooks compared them using `bge-small`; the deployed app uses Gemini embeddings.
- **Classification:** XGBoost baseline 74.6% → **77.9%** with SMOTE (macro-F1 0.70 → 0.75). A fine-tuned DistilBERT reached 82.9% overall but scored F1 = 0.00 on the two scarcest classes (AUTOMOBILE, BPO), where SMOTE-XGBoost still managed 0.40–0.50, so the classical model is the one deployed.

## Engineering notes
- **Tests:** pytest covers auth, ownership isolation, bad inputs and RAG failures, with fake models so no API calls are made.
- **Security:** fail-closed config (no keys → refuses to start), constant-time key comparison, Argon2id, other users' data returns 404, prompt-injection fencing in the RAG prompt, no secrets in git (history scanned).
- **No local embedding model:** embeddings come from an API and vectors are searched in memory, which keeps the app small enough for serverless hosting.

## Known limitations
- Open sign-up: anyone can create accounts, so the daily caps are what protect the shared AI key. For a public launch add email verification or a CAPTCHA.
- Skill vocabulary is ~110 terms; it misses skills outside it and needed manual cleaning of noisy terms.
- Long texts are cut to 6,000 characters before embedding.
- `create_all` without migrations; no rate limit on matching or refresh tokens yet.
- The AI coach's quality depends on the hosted LLM; answers are grounded in provided text but not formally evaluated.

See `ROADMAP.md` for what's next.
