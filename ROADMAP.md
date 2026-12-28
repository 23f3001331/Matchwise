# MatchWise roadmap

Tick items as you finish them (`- [x]`). Commit this file with each milestone so the git history shows progress.

## Milestone 1: Core complete (done in this migration)
- [x] FastAPI backend replaces Flask + Gradio Space
- [x] Pydantic models, JWT auth, per-user data isolation
- [x] Chroma vector store + LangChain RAG chain (`/ask`)
- [x] Vue frontend: login, match, history, AI coach
- [x] 73 backend tests, ruff, GitHub Actions CI
- [x] Dockerfiles + compose (`web`, `api`, `chroma`)

## Milestone 2: Verify on your machine (finish first)
- [ ] `pytest` passes locally (`cd backend && pytest`)
- [ ] Run the API with your real `ml/` files; try every endpoint in `/docs`
- [ ] Pin `xgboost` in `backend/pyproject.toml` to your training version
- [ ] Generate and commit the demo sample (`python -m scripts.make_sample`) + `git add -f ml/*.pkl`
- [ ] `/ask` returns a sensible answer with a real HF token
- [ ] `docker compose up --build` works end to end
- [ ] Screenshots in README; CI badge green

## Milestone 3: Polish (pick 2–3)
- [ ] Deploy (see README) and put the live link at the top of the README
- [ ] Hybrid overall score: weight embedding + TF-IDF + skill coverage, calibrated on labelled pairs (your Day 5 idea)
- [ ] Evaluate the RAG answers: a small set of questions, rate groundedness (LangSmith or a notebook)
- [ ] PDF resume upload (`pypdf`) instead of pasting text
- [ ] Postgres + Alembic migrations
- [ ] Rate limiting (`slowapi`), refresh tokens

## Milestone 4: Stretch / learning
- [ ] LangGraph agent: analyse → find gaps → rewrite bullets → re-score loop
- [ ] LangSmith tracing (just env vars, see `.env.example`)
- [ ] Hybrid classifier: DistilBERT for common classes, SMOTE-XGBoost for scarce ones (your Day 7 idea)
