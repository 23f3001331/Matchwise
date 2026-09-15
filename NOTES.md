Resume dataset: 2484 resumes, 24 categories, imbalanced (22-120 per category), no nulls
Jobs dataset: filtered to 24 matched categories via keyword search, capped at 600/category, total ~10,871 rows
Known limitation: category coverage in job postings varies hugely (ARTS/AVIATION thin, ENGINEERING/SALES abundant) — documented, not hidden

## Text quality observations (Day 1 EDA)
- Resumes: irregular multi-space formatting (harmless with .split()), no clear section delimiters (headers embedded inline), otherwise clean readable text
- Job descriptions: cleaner structure with clear section labels, but sentences frequently glued together without spacing after periods (e.g. "customers.Insures") — requires regex fix before tokenization
- No major encoding/garbling issues in either dataset