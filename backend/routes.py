from flask import Blueprint, request, jsonify
from gradio_client import Client
from models import db, Resume, JobDescription, MatchResult

main_bp = Blueprint('main', __name__)

hf_client = Client("ruchi926/matchwise-inference")

def run_match(resume_text, jd_text):
    embedding_score, tfidf_score, matched_skills, missing_skills = hf_client.predict(
        resume_text=resume_text,
        jd_text=jd_text,
        api_name="/predict"
    )
    return {
        "embedding_score": embedding_score,
        "tfidf_score": tfidf_score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills
    }

@main_bp.route('/upload-resume', methods=['POST'])
def upload_resume():
    data = request.get_json()
    resume = Resume(user_id=data['user_id'], text=data['text'], version_label=data.get('version_label', 'v1'))
    db.session.add(resume)
    db.session.commit()
    return jsonify({'resume_id': resume.id}), 201

@main_bp.route('/submit-jd', methods=['POST'])
def submit_jd():
    data = request.get_json()
    jd = JobDescription(user_id=data['user_id'], title=data.get('title', ''), text=data['text'])
    db.session.add(jd)
    db.session.commit()
    return jsonify({'jd_id': jd.id}), 201

@main_bp.route('/match', methods=['POST'])
def match():
    data = request.get_json()
    resume = Resume.query.get(data['resume_id'])
    jd = JobDescription.query.get(data['jd_id'])

    result = run_match(resume.text, jd.text)

    matched = result.get('matched_skills') or []
    missing = result.get('missing_skills') or []

    match_result = MatchResult(
        resume_id=resume.id,
        jd_id=jd.id,
        tfidf_score=result.get('tfidf_score'),
        embedding_score=result.get('embedding_score'),
        matched_skills=','.join(matched) if isinstance(matched, list) else str(matched),
        missing_skills=','.join(missing) if isinstance(missing, list) else str(missing)
    )
    db.session.add(match_result)
    db.session.commit()

    return jsonify(result), 200

@main_bp.route('/match-direct', methods=['POST'])
def match_direct():
    data = request.get_json()
    result = run_match(data['resume_text'], data['jd_text'])
    return jsonify(result), 200