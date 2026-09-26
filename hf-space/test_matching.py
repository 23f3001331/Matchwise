from matching import get_embedding_similarity, get_tfidf_similarity, get_skill_gap
import pandas as pd

resumes = pd.read_csv('../ml/data/resumes_tokenized.csv')
jobs_filtered = pd.read_csv('../ml/data/jobs_tokenized.csv')

resume = "Experienced Python developer, strong leadership skills"
jd = "Looking for a Python engineer with leadership experience"

print("Embedding score:", get_embedding_similarity(resume, jd))
print("TF-IDF score:", get_tfidf_similarity(resume, jd))
print("Skill gap (synthetic):", get_skill_gap(resume, jd))

real_resume = resumes['Resume_str'].iloc[0]
real_jd = jobs_filtered['description'].iloc[7826]
print("Skill gap (real data):", get_skill_gap(real_resume, real_jd))