from flask import Blueprint, request, jsonify
import requests
from models import db, Resume, JobDescription, MatchResult

main_bp = Blueprint('main', __name__)

HF_SPACE_URL = "https://your-username-matchwise.hf.space"  # update after deployment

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

    response = requests.post(f"{HF_SPACE_URL}/match", json={
        "resume_text": resume.text,
        "jd_text": jd.text
    })
    result = response.json()

    match_result = MatchResult(
        resume_id=resume.id,
        jd_id=jd.id,
        tfidf_score=result.get('tfidf_score'),
        embedding_score=result.get('embedding_score'),
        matched_skills=','.join(result.get('matched_skills', [])),
        missing_skills=','.join(result.get('missing_skills', []))
    )
    db.session.add(match_result)
    db.session.commit()

    return jsonify(result), 200

@main_bp.route('/match-direct', methods=['POST'])
def match_direct():
    data = request.get_json()
    response = requests.post(f"{HF_SPACE_URL}/match", json={
        "resume_text": data['resume_text'],
        "jd_text": data['jd_text']
    })
    return jsonify(response.json()), 200