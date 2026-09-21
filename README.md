# MatchWise

An AI-powered resume-JD matching and role-prediction tool, combining classical NLP (TF-IDF) and deep learning (sentence embeddings, fine-tuned DistilBERT) with a Flask + Vue full-stack app.

## Architecture (draft)
- ML inference (matching + prediction) served via a Hugging Face Space API
- Flask backend (auth, data storage, calls the inference API)
- Vue + Bootstrap frontend

## Status
Day 1: dataset exploration in progress.