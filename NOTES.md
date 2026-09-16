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