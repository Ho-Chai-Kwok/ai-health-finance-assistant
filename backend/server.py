"""One server for the whole backend, as deployed on Hugging Face Spaces.

  /            trading agent + nutrition RAG chat   (trading_app.py, FastAPI)
  /nutrition   food search, photo recognition, meal logs (food_app.py, Flask)

Run locally:  uvicorn server:app --port 7860
"""
import os

from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.wsgi import WSGIMiddleware

from food_app import app as food_flask_app
from trading_app import app

# Comma-separated list, e.g. "https://food-ai-beta.vercel.app". Unset = any
# origin (fine locally; set it in production).
origins = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "*").split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)
app.mount("/nutrition", WSGIMiddleware(food_flask_app))
