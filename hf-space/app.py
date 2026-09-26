import spaces
import gradio as gr
from matching import get_embedding_similarity, get_tfidf_similarity, get_skill_gap

@spaces.GPU
def match(resume_text, jd_text):
    embedding_score = get_embedding_similarity(resume_text, jd_text)
    tfidf_score = get_tfidf_similarity(resume_text, jd_text)
    skills = get_skill_gap(resume_text, jd_text)
    return embedding_score, tfidf_score, skills["matched_skills"], skills["missing_skills"]

demo = gr.Interface(
    fn=match,
    inputs=[gr.Textbox(label="Resume Text"), gr.Textbox(label="JD Text")],
    outputs=[
        gr.Number(label="Embedding Score"),
        gr.Number(label="TF-IDF Score"),
        gr.JSON(label="Matched Skills"),
        gr.JSON(label="Missing Skills")
    ]
)

demo.launch()