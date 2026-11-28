# Container image for the whole backend (Google Cloud Run, Hugging Face
# Spaces, EC2...). Runs anywhere: docker build -t ai-health-finance . && docker run -p 7860:7860 ai-health-finance
FROM python:3.10-slim

RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Run as a non-root user (Hugging Face Spaces require uid 1000).
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    HF_HOME=/home/user/.cache/huggingface \
    PYTHONUNBUFFERED=1
WORKDIR /home/user/app

RUN pip install --no-cache-dir --user torch==2.1.0 --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Bake both models into the image so a waking server doesn't download
# ~600 MB first: the Food-101 image model and the fine-tuned DistilBERT.
ARG FOOD_BERT_MODEL=JacksonKwok/food-nutrition-distilbert
ENV FOOD_BERT_MODEL=${FOOD_BERT_MODEL}
RUN python -c "from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification as M; \
pipeline('image-classification', model='nateraw/food'); \
AutoTokenizer.from_pretrained('${FOOD_BERT_MODEL}'); M.from_pretrained('${FOOD_BERT_MODEL}')"

COPY --chown=user . .

EXPOSE 7860
# Cloud Run sets $PORT; default 7860 elsewhere.
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-7860}"]
