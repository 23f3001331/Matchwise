import joblib
import json
import re
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Load pretrained embedding model once, at import time
embedding_model = SentenceTransformer('BAAI/bge-small-en-v1.5')

def get_embedding_similarity(resume_text, jd_text):
    resume_vec = embedding_model.encode([resume_text])
    jd_vec = embedding_model.encode([jd_text])
    score = cosine_similarity(resume_vec, jd_vec)[0][0]
    return float(score)

# Load the vectorizer trained on Day 3/7
tfidf_vectorizer = joblib.load('tfidf_vectorizer_classifier.pkl')

def get_tfidf_similarity(resume_text, jd_text):
    resume_vec = tfidf_vectorizer.transform([resume_text])
    jd_vec = tfidf_vectorizer.transform([jd_text])
    score = cosine_similarity(resume_vec, jd_vec)[0][0]
    return float(score)

# Load skill vocabulary
with open('skills_vocab.json', 'r') as f:
    skills_vocab = json.load(f)

def get_skill_gap(resume_text, jd_text):
    resume_lower = resume_text.lower()
    jd_lower = jd_text.lower()
    
    resume_skills = [skill for skill in skills_vocab if re.search(r'\b' + re.escape(skill) + r'\b', resume_lower)]
    jd_skills = [skill for skill in skills_vocab if re.search(r'\b' + re.escape(skill) + r'\b', jd_lower)]
    
    matched = [skill for skill in jd_skills if skill in resume_skills]
    missing = [skill for skill in jd_skills if skill not in resume_skills]
    
    return {"matched_skills": matched, "missing_skills": missing}