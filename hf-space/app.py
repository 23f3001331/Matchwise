from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class MatchRequest(BaseModel):
    resume_text: str
    jd_text: str

@app.get("/")
def health():
    return {"status": "MatchWise inference API running"}

@app.post("/predict-category")
def predict_category(resume_text: str):
    # TODO: load model, run prediction
    return {"category": "placeholder"}

@app.post("/match")
def match(req: MatchRequest):
    # TODO: TF-IDF + embedding similarity
    return {"tfidf_score": 0.0, "embedding_score": 0.0}