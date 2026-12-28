Resume dataset: 2484 resumes, 24 categories, imbalanced (22-120 per category), no nulls
Jobs dataset: filtered to 24 matched categories via keyword search, capped at 600/category, total ~10,871 rows
Known limitation: category coverage in job postings varies hugely (ARTS/AVIATION thin, ENGINEERING/SALES abundant) — documented, not hidden

## Text quality observations (Day 1 EDA)
- Resumes: irregular multi-space formatting (harmless with .split()), no clear section delimiters (headers embedded inline), otherwise clean readable text
- Job descriptions: cleaner structure with clear section labels, but sentences frequently glued together without spacing after periods (e.g. "customers.Insures") — requires regex fix before tokenization
- No major encoding/garbling issues in either dataset

## Day 2 — Preprocessing findings
- Built manual tokenizer, punctuation removal, stopword filtering from scratch
- Found and fixed: glued sentences (missing space after periods), words merged by slashes/hyphens
- Found and fixed: 7 rows in job descriptions had null text, dropped before processing
- Known limitation: glued-sentence fix can incorrectly split abbreviations (e.g. "U.S." → "U. S.")
- Decision: kept standalone numbers in tokens (may carry signal like years of experience)

## Day 3 — TF-IDF matching
- Reviewed TF-IDF formula by hand on toy examples before using sklearn
- Fit TfidfVectorizer on resumes (5000 features), reused same vectorizer (.transform, not .fit_transform) on job descriptions so both live in the same vector space
- Built cosine similarity matching: given a resume, rank all job postings by similarity score
- Sanity check: top matches for sample resumes roughly align with their labeled Category

## Day 4 — Skill vocabulary
- Built word-frequency counter from scratch, found raw top frequencies were dominated by generic job-posting language (experience, team, role) not real skills
- Pivoted to candidate-list validation approach: checked ~40 hand-picked skill terms against real frequency in job postings
- Found and fixed 2 bugs: exact-match vs substring-match bug (caused 'r' to match 1.9M times via substring), and multi-word skills needing full-text search instead of tokenized word matching
- Dropped 'r' from vocabulary — too ambiguous as standalone token
- Final vocabulary: kept skills at 30+ occurrence threshold, saved to skills_vocab.json
## Day 5 — Embedding-based matching (bge-small)
- Encoded resumes and job descriptions using pretrained bge-small-en-v1.5 (384-dim vectors)
- Compared against Day 3's TF-IDF results on the same test resume (HR category)
- Findings: embeddings produced much higher, more confident similarity scores (0.73-0.75 vs TF-IDF's 0.26-0.28)
- Embeddings correctly surfaced "Office and HR Administrator" as top match
- Found a real limitation: embeddings ranked a HEALTHCARE-category job ("Account Director, Medical Communications") above several genuine HR postings — likely due to shared general professional/administrative vocabulary, not role-specific similarity
- Conclusion: TF-IDF stayed more conservative but category-consistent; embeddings had higher confidence but some semantic drift. A hybrid approach (embeddings + skill-vocabulary keyword signal) may reduce this drift — worth exploring
## Day 6 — RAG (Retrieval-Augmented Generation)
- Learned RAG concept: retrieve relevant context, feed it + question into LLM prompt, get grounded answer instead of generic one
- Hit real infrastructure issue: Hugging Face deprecated old api-inference.huggingface.co endpoint in favor of Inference Providers (router.huggingface.co) — required fine-grained token with "Make calls to Inference Providers" permission
- Built working RAG pipeline: retrieval = pulling real resume/JD/match data (no vector DB needed, data already structured), generation = Llama-3.1-8B-Instruct via HF Inference Providers
- Validated with comparison: same question with vs without retrieved context — with-context answer was specific and grounded in actual resume/JD content; without-context answer was generic
## Day 6 wrap-up
RAG pipeline complete: retrieval + LLM generation working, validated with/without-context comparison, security issue (exposed token) found and fixed via .env.
## Day 7 (Part 1) — Classical prediction: XGBoost + SMOTE
- Baseline XGBoost (TF-IDF features): 74.6% accuracy, but per-class analysis showed severe underperformance on minority categories (AGRICULTURE F1=0.35, BPO F1=0.40, AUTOMOBILE F1=0.44) — directly tied to class imbalance identified in Day 1 EDA
- Added stratified train/test split + SMOTE oversampling (applied only to training data, after split, to avoid test-set leakage)
- Result: accuracy improved to 77.9%, macro-avg F1 improved from 0.70 to 0.75
- Per-class effect was uneven: AGRICULTURE improved substantially (F1 0.35→0.70), BPO improved modestly (0.40→0.50), but AUTOMOBILE slightly declined (0.44→0.40) — shows SMOTE's synthetic oversampling doesn't uniformly help all minority classes, likely depends on how much genuine diversity exists in the few real examples available to interpolate from
## Day 7 (Part 2) — DistilBERT fine-tuning
- Fine-tuned distilbert-base-uncased (3 epochs, Colab T4 GPU, ~2.5 min training time) for resume category classification
- Result: 82.9% accuracy, beating classical XGBoost+SMOTE (77.9%)
- KEY FINDING: DistilBERT performed excellently on well-represented categories (near-perfect on ACCOUNTANT, FINANCE, HR, BUSINESS-DEVELOPMENT) but completely failed (F1=0.00) on the two most data-scarce categories: AUTOMOBILE (~29 total examples) and BPO (~18 total examples)
- By contrast, XGBoost+SMOTE handled these same scarce categories much more gracefully (AUTOMOBILE F1=0.40, BPO F1=0.50) — SMOTE's synthetic oversampling gave it enough signal where DistilBERT, with no such mechanism and ~66M parameters needing more data, essentially gave up on those classes
- PRINCIPLE: deep learning's advantage is conditional on data volume — not universally "better," better specifically when there's enough data to justify its larger capacity
- FUTURE README TALKING POINT: potential hybrid design — DistilBERT for well-represented categories, fall back to SMOTE-augmented classical model for severely underrepresented ones
## Days 8 (Sept 22-26) — Flask backend, inference functions, skill vocabulary expansion
- Built Flask app skeleton (backend/app.py) with SQLAlchemy database schema: User, Resume, JobDescription, MatchResult models, supporting multi-resume/multi-JD history and ranking features
- Built matching.py with three core inference functions: get_embedding_similarity, get_tfidf_similarity, get_skill_gap — all tested standalone before wiring into the API
- Learned and applied the train-once/apply-many pattern at inference time: loaded saved, pre-fitted TF-IDF vectorizer via .transform() rather than refitting on new user input — same principle applies across TF-IDF, embeddings, and classifier models
- Expanded skill vocabulary from ~30 hand-picked terms to a validated ~110 terms, sourced from O*NET (Software Skills, Essential Skills, Knowledge files) combined with per-category TF-IDF extraction from own job postings data — filtered from 8,795 total candidates down via real-frequency validation
- Found and fixed a substring-matching bug in get_skill_gap (single-letter terms like "r" were matching inside any word) — fixed using regex word-boundary matching
- Found that automated frequency validation still let some noise through (company names, stray fragments) — required a manual review pass to catch what statistics alone missed
- Started FastAPI application (hf-space/app.py) with basic routing structure, to be deployed to Hugging Face Spaces as the dedicated inference layer, separate from the Flask application
## Day 9 — Full-stack integration, HF Spaces deployment
- Built Flask auth (register/login) and core routes (upload, submit JD, match)
- Built Vue frontend: resume/JD input, match results display
- Fixed CORS issue (flask-cors) for cross-origin frontend-backend communication
- Deployed inference layer to Hugging Face Spaces — pivoted from planned FastAPI/Docker to Gradio due to HF's Docker SDK becoming paid-only (recent platform change)
- Hit and resolved: gradio/huggingface_hub version conflicts, HF's binary file Xet storage requirement, git history issues from repo reset, ZeroGPU-only free tier requiring @spaces.GPU decorator (another recent platform change)
- Fixed a real duplicate-function bug: old requests-based match_direct() silently overrode the new gradio_client version in routes.py — Python uses last-defined function when names collide
- End-to-end chain now fully working: Vue -> Flask -> deployed HF Space (TF-IDF + embeddings + skill-gap) -> back to Vue
- Key lesson: real-world deployment involves navigating platform changes and infrastructure quirks that don't show up in tutorials — genuine, valuable debugging experience
## Day 10 — Dashboard polish + history
- Built HistoryPanel.vue component, fetches and displays past matches from /history/<user_id>
- Used defineExpose to let parent component (App.vue) trigger history refresh after a new match completes
- Redesigned full UI: card-based layout, color-coded skill tags (green=matched, red=missing), score boxes
- Fixed real bugs: stray text pasted into template, template syntax accidentally placed inside script block, component name/file casing mismatch
## Day 11 — Migration to a single FastAPI service + LangChain RAG
- Audit of the repo: Vue frontend hard-coded `user_id: 1` and `127.0.0.1:5000` (no real login); Flask trusted `user_id` from the request body, so any caller could read any user's history; `ml/data` and `*.pkl` were git-ignored, so a fresh clone could not run; `hf-space/requirements.txt` had `scikit-learn=1.9.1` (single `=`, invalid pip syntax).
- Replaced Flask + Gradio Space with one FastAPI app: Pydantic v2 models, SQLAlchemy 2.0, JWT (PyJWT) + Argon2id, user id taken from the token, other users' data returns 404.
- RAG is now real retrieval: job-posting embeddings (bge-small, from Day 5) stored in Chroma and queried through a LangChain LCEL chain (retriever -> prompt -> LLM -> parser). Retrieval targets postings similar to the resume, so the coach can talk about roles beyond the single pasted JD.
- Kept scoring and skill-gap as plain Python: LangChain adds no value there, only to the retrieval and generation step.
- Tests inject fakes for the embedder, vector store and LLM, so 73 tests run in ~10 s with no model download; verified the real Vue `api.js` against the real server over HTTP (login, expiry handling, CORS preflight).
- Lesson: a project is only done when a stranger can clone it and run it: committed small trained artifacts and a demo data sample, and documented how to regenerate them.
