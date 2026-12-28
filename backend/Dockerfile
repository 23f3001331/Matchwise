FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ANONYMIZED_TELEMETRY=False HF_HOME=/opt/hf
WORKDIR /srv
RUN pip install --no-cache-dir uv

# CPU-only torch first (~2 GB smaller than the default CUDA wheel), then everything else.
RUN uv pip install --system torch --index-url https://download.pytorch.org/whl/cpu
COPY pyproject.toml .
RUN uv pip install --system -r pyproject.toml --extra ml

# Bake the embedding model into the image so containers start without downloading it.
ARG EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
RUN python -c "from sentence_transformers import SentenceTransformer as S; S('${EMBEDDING_MODEL}')"

COPY app ./app
COPY scripts ./scripts
RUN useradd -m appuser && mkdir -p /data/db && chown -R appuser /data /opt/hf
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
