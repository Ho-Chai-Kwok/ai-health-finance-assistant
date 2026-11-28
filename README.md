# AI Health Finance Assistant — AI Nutrition & Trading

> A full-stack AI application combining computer vision, NLP, and LLM agents
> to analyse food nutrition and generate stock trading signals.
> Built in 5 weeks as part of a self-directed AI engineering curriculum.

**🌐 Live Demo:** https://food-ai-beta.vercel.app
(the backend runs on Google Cloud Run and sleeps overnight; the first visit after a quiet spell takes about a minute while it loads the ML models)

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [ML Pipeline](#ml-pipeline)
- [Screenshots](#screenshots)
- [Getting Started](#getting-started)
- [Deployment](#deployment)
- [Project Structure](#project-structure)
- [Known Limitations](#known-limitations)
- [What I Learned](#what-i-learned)

---

## Features

### 🍎 Food Analyser
- Search **8,000+ foods** from a real USDA nutrition database stored in Snowflake
- Log meals and track daily **calories, protein, carbs, fat, fiber and sugar**
- View full meal history with per-meal macro breakdowns
- AI food scanner — photograph any food → instant nutrition data *(runs locally, requires 2GB RAM)*
- **DistilBERT** model fine-tuned on 140 food examples classifies food into 7 nutrition categories

### 📈 Trading AI
- **LangGraph** agent analyses any stock ticker: a year of prices (yfinance) + web news (DuckDuckGo)
- **Technical indicators** (`backend/indicators.py`): 20/50/200-day averages, RSI, MACD,
  1/3/6-month momentum, annualised volatility, max drawdown, 52-week range
- **Transparent score** from -100 to +100: every indicator adds or removes points with a
  reason, plus news sentiment; BUY at +25 or more, SELL at -25 or less, HOLD in between
- The LLM **explains** the score (reasoning, bull and bear case, target) but can't override it
- **Charts**: price with 20/50-day averages (1M / 3M / 6M), RSI with 30/70 bands, score breakdown
- Watchlist (**AAPL, TSLA, NVDA, GOOGL, MSFT**) analysed in parallel, cached for an hour and
  refreshed in the background, so it opens instantly
- Educational demo, not financial advice

### 🤖 Nutrition Chat (RAG)
- Ask any nutrition question in plain English
- **RAG pipeline**: ChromaDB vector search over 500 foods → GPT-3.5 answer
- Suggestion chips for quick questions
- Source attribution showing which foods informed the answer
- Powered by **LangChain + OpenAI Embeddings + ChromaDB**

### 🗄️ Data Pipeline
- **8,000 food entries** generated from USDA data, loaded via S3 → Snowflake COPY INTO
- Clean schema with automated **nutrition categorisation** (high_protein, low_calorie, etc.)
- Snowflake **Tasks** for scheduled pipeline automation
- AWS Lambda trigger: CSV upload to S3 → auto-load into Snowflake
- Meal logs persisted in Snowflake `CLEAN.MEAL_LOGS` table

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | React Native Web + Expo | Cross-platform UI |
| **Deployment** | Vercel | Frontend hosting |
| **Food ML** | nateraw/food (Food-101) | Image classification, 101 food classes |
| **Nutrition NLP** | DistilBERT fine-tuned | Food → nutrition category |
| **Food Backend** | Flask + PyTorch + HuggingFace | ML inference API |
| **Trading Agent** | LangGraph + LangChain | Multi-node AI agent |
| **LLM** | GPT-3.5-turbo | Sentiment, signals, chat |
| **RAG** | ChromaDB + OpenAI Embeddings | Nutrition Q&A |
| **Database** | Snowflake | 8,000 foods + meal logs |
| **Cloud** | AWS EC2 + S3 + Lambda | Compute + storage + pipelines |
| **Containers** | Docker + DockerHub | Containerised APIs |
| **Tunnel** | Cloudflare Tunnel | HTTPS for EC2 APIs |
| **Data ingestion** | AWS S3 → Snowflake COPY INTO | Bulk food data loading |

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Vercel (Frontend)                   │
│           React Native Web + Expo                    │
│  Home | Scan | Meals | Trading | Chat                │
└──────────────┬──────────────────────┬────────────────┘
               │ HTTPS                │ HTTPS
               ▼                      ▼
┌──────────────────────┐  ┌──────────────────────────┐
│    Food API          │  │      Trading API          │
│    Flask :5001       │  │      FastAPI :8000        │
│    Docker on EC2*    │  │      Docker on EC2*       │
│                      │  │                           │
│  GET  /health        │  │  POST /trading/analyse    │
│  GET  /food/<name>   │  │  GET  /trading/watchlist  │
│  POST /predict/image │  │  POST /food/ask           │
│  POST /analyse       │  │  GET  /food/recommend/    │
│  GET  /history       │  │       <goal>              │
└──────────┬───────────┘  └────────────┬──────────────┘
           │                           │
           ▼                           ▼
┌──────────────────┐        ┌──────────────────────┐
│    Snowflake     │        │      OpenAI API       │
│    FOOD_DB       │        │   GPT-3.5-turbo       │
│                  │        │   text-embedding-ada  │
│  RAW.USDA_FOODS  │        └──────────────────────┘
│  CLEAN.FOODS     │
│  CLEAN.MEAL_LOGS │        ┌──────────────────────┐
│  CLEAN.DAILY_    │        │     ChromaDB          │
│  STATS           │        │  In-memory vector     │
└──────────────────┘        │  store (500 foods)    │
                            └──────────────────────┘
```

---

\* Originally two containers on AWS EC2 behind Cloudflare Tunnel. The live
demo now runs both APIs in **one container on Google Cloud Run**
(`backend/server.py`: trading + chat at `/`, food API at `/nutrition`), and
uses a bundled USDA food table when Snowflake isn't configured — see
[Deployment](#deployment).

---

## ML Pipeline

### Food Scanning
```
User uploads photo
        ↓
Food-101 Classifier (nateraw/food, ViT model)
        ↓
Top food prediction (e.g. "ramen", 99.6% confidence)
        ↓
DistilBERT → nutrition category (e.g. "high_carbohydrate")
        ↓
Snowflake CLEAN.FOODS → exact macros
        ↓
{ calories, protein, carbs, fat, fiber, sugar }
```

### Trading AI Agent (LangGraph)
```
Stock ticker (e.g. AAPL)
        ↓
[Node 1] fetch_price  → 1 year of daily closes via yfinance → indicators + chart series
        ↓
[Node 2] fetch_news   → DuckDuckGo web search
        ↓
[Node 3] sentiment    → LLM scores the news -1.0 to +1.0
        ↓
[Node 4] score_node   → points per indicator + sentiment → BUY / HOLD / SELL, risk level
        ↓
[Conditional] no live price → skip_node (HOLD, "data unavailable")
        ↓
[Node 5] explain_node → LLM explains the score: reasoning, bull/bear case, target price
```

### RAG Nutrition Chat
```
User question: "What should I eat for muscle building?"
        ↓
OpenAI Embeddings → query vector
        ↓
ChromaDB similarity search → top 5 relevant food documents
        ↓
GPT-3.5 answers using retrieved context
        ↓
Answer + source food names
```

### DistilBERT Fine-tuning
```
140 food examples across 7 categories
        ↓
DistilBERT tokenizer (max_length=32)
        ↓
Fine-tuned 20 epochs (lr=2e-5)
        ↓
100% accuracy on test set:
  "grilled chicken" → high_protein  ✅
  "chocolate cake"  → high_sugar    ✅
  "kale salad"      → low_calorie   ✅
  "white rice"      → high_carb     ✅
  "olive oil"       → high_fat      ✅
```

---

## Getting Started

### Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.10+ | Backend APIs |
| Node.js | 18+ | Frontend |
| Docker | Latest | Containerisation |
| Snowflake | Free trial | Database |
| OpenAI | API key | LLM + Embeddings |
| AWS | Free tier | EC2 + S3 |

### 1. Clone the repository

```bash
git clone https://github.com/Ho-Chai-Kwok/ai-health-finance-assistant.git
cd ai-health-finance-assistant
```

### 2. Run the backend

```bash
cd backend
pip install torch==2.1.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt

export OPENAI_API_KEY=your_key            # optional: trading agent + chat
# Fine-tuned DistilBERT: put it in backend/food_bert_model/, or use the Hub copy
export FOOD_BERT_MODEL=your-hf-username/food-nutrition-distilbert

uvicorn server:app --port 7860
# ✅ Food API at http://localhost:7860/nutrition, trading + chat at http://localhost:7860
```

Without `SNOWFLAKE_*` set, food data comes from `backend/data/foods.csv`
(USDA SR Legacy + Survey/FNDDS: 13,124 ingredients and dishes, rebuilt
with `scripts/build_food_csv.py`); searches that match no USDA food fully
get a labelled gpt-4o-mini estimate (`backend/ai_estimate.py`); and
meal logs go to a local SQLite file. Set `SNOWFLAKE_ACCOUNT`,
`SNOWFLAKE_USER` and `SNOWFLAKE_PASSWORD` to use the Snowflake pipeline
instead. Or run it all with `docker compose up --build` (see `.env.example`).

### 3. Run the Frontend

```bash
cd frontend
npm install
EXPO_PUBLIC_API_URL=http://localhost:7860 npx expo start --web
# ✅ Opens at http://localhost:8081
```

---

## Deployment

| Part | Where | How |
|------|-------|-----|
| Backend (both APIs) | Google Cloud Run (europe-west1), 1 vCPU / 2 GiB, max 1 instance, scales to zero | `gcloud run deploy --source backend` builds `backend/Dockerfile` with Cloud Build |
| OpenAI key | Google Secret Manager | Mounted as `OPENAI_API_KEY` |
| Fine-tuned DistilBERT | [Hugging Face Hub](https://huggingface.co/JacksonKwok/food-nutrition-distilbert) | Baked into the image at build time (`FOOD_BERT_MODEL`) |
| Frontend | Vercel | `frontend/vercel.json`; `EXPO_PUBLIC_API_URL` points at the Cloud Run URL |
| Keep-warm | Cloud Scheduler | `GET /nutrition/health` every 10 min, 08:00–22:00 UK time |

```bash
cd backend
gcloud run deploy foodai-api --source . --region europe-west1 --port 7860 \
  --memory 2Gi --cpu 1 --min-instances 0 --max-instances 1 --cpu-boost \
  --allow-unauthenticated \
  --set-env-vars ALLOWED_ORIGINS=https://food-ai-beta.vercel.app,OPENAI_MODEL=gpt-4o-mini \
  --set-secrets OPENAI_API_KEY=openai-api-key:latest
```

Cost guards: max 1 instance, a billing budget alert, and `backend/limits.py`
(30 AI requests per visitor per hour, 400 per day). The same image also
runs on Hugging Face Spaces (`backend/README.md` has the Space config).

The original AWS setup (Docker images on EC2, HTTPS through Cloudflare
Tunnel, data in Snowflake via S3 → Lambda → COPY INTO) still works with the
same code: build `backend/Dockerfile` on EC2 and set the `SNOWFLAKE_*`
variables.

---

## Project Structure

```
ai-health-finance-assistant/
│
├── backend/                     # Both APIs in one service (Google Cloud Run)
│   ├── server.py                # FastAPI app; mounts the Flask food API at /nutrition
│   ├── food_app.py              # Routes: /health /food /predict /analyse /history
│   ├── ml_predictor.py          # Food-101 + DistilBERT inference
│   ├── trading_app.py           # Routes: /trading/analyse /watchlist /food/ask
│   ├── trading_agent.py         # LangGraph 5-node trading agent
│   ├── food_rag.py              # ChromaDB RAG pipeline
│   ├── food_data.py             # Snowflake, or bundled USDA data in SQLite
│   ├── limits.py                # Per-visitor and daily AI spending limits
│   ├── data/foods.csv           # USDA SR Legacy + FNDDS, 13,124 foods (per 100 g)
│   ├── ai_estimate.py           # Labelled AI nutrition estimates for anything else
│   ├── auth.py                  # Verifies Supabase Auth sign-ins (JWKS, ES256)
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                    # React Native Web (Expo), deployed on Vercel
│   ├── App.js                   # Navigation container + tab bar
│   ├── app.json · vercel.json
│   ├── screens/                 # Home, Scan, Meals, Trading, Chat
│   ├── components/              # MacroCard, SignalBadge, LoadingSpinner
│   ├── services/                # foodApi.js, tradingApi.js (EXPO_PUBLIC_API_URL)
│   └── constants/colors.js
│
├── scripts/build_food_csv.py    # Rebuilds backend/data/foods.csv from USDA
├── docker-compose.yml           # Run the backend locally in Docker
└── README.md
```

---

## API Reference

### Food API (`/nutrition`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/food/<name>` | Look up food nutrition |
| POST | `/predict/image` | Classify food photo |
| POST | `/analyse` | Analyse meal + log to Snowflake |
| GET | `/history` | Get meal history |

**Example — analyse a meal:**
```bash
curl -X POST http://localhost:7860/nutrition/analyse \
  -H 'Content-Type: application/json' \
  -d '{
    "meal_name": "lunch",
    "items": [
      {"name": "chicken", "quantity": 1},
      {"name": "brown rice", "quantity": 0.5},
      {"name": "broccoli", "quantity": 1}
    ]
  }'
```

**Response:**
```json
{
  "meal": "lunch",
  "totals": {
    "calories": 328.0,
    "protein": 36.9,
    "carbs": 27.5,
    "fat": 5.1,
    "fiber": 6.8,
    "sugar": 2.6
  },
  "breakdown": [...],
  "logged_at": "2026-05-30T12:00:00"
}
```

### Trading API (`/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/trading/analyse` | Run Trading AI on a ticker |
| GET | `/trading/watchlist` | Analyse AAPL, TSLA, NVDA, GOOGL, MSFT |
| POST | `/food/ask` | Ask a nutrition question (RAG) |
| GET | `/food/recommend/<goal>` | Food recommendations by goal |

**Example — analyse a stock:**
```bash
curl -X POST http://localhost:7860/trading/analyse \
  -H 'Content-Type: application/json' \
  -d '{"ticker": "NVDA"}'
```

**Response:**
```json
{
  "ticker": "NVDA",
  "signal": "BUY",
  "confidence": 0.78,
  "risk_level": "MEDIUM",
  "sentiment": "POSITIVE",
  "reasoning": "Strong momentum with positive analyst sentiment...",
  "price": 875.50
}
```

---

## Known Limitations

| Limitation | Reason | Workaround |
|-----------|--------|-----------|
| First visit after a quiet spell takes ~1 minute | Cloud Run scales to zero; the keep-warm ping only runs 08:00–22:00 UK | Visit once to wake it; it stays fast after that |
| Meal logs reset when the server restarts | Demo stores them in a local SQLite file | Set `SNOWFLAKE_*` for persistent logs |
| Yahoo Finance / DuckDuckGo can rate-limit | Shared cloud IPs | The agent falls back to "no news" and still returns a signal |
| Trading watchlist is cached for an hour | It runs the agent for 5 tickers (10 model calls) | Analyse a single ticker for fresh results |
| RAG loads on first chat message | ChromaDB is built from 800 foods on first request | First message ~10s, then instant |

---

## What I Learned

### Week 1 — Cloud Foundations + Docker
- AWS (EC2, S3, IAM, Security Groups), Azure VM, Docker, Docker Compose
- Deployed a containerised Flask API to EC2 with automatic restart
- Built a static S3 website, solved public access block issues

### Week 2 — Snowflake + Data Pipelines
- Snowflake architecture (warehouses, databases, schemas, stages)
- Bulk loading 8,000 food records via `COPY INTO` from S3
- Snowflake Tasks for scheduled pipeline automation
- AWS Lambda triggered by S3 uploads → loads new data to Snowflake
- Python `snowflake-connector` for programmatic access

### Week 3 — PyTorch + TensorFlow + BERT
- PyTorch tensors, autograd, nn.Module, training loops
- Transfer learning with MobileNetV2 and ResNet on Food-101 (58% accuracy)
- HuggingFace Transformers: BERT embeddings, tokenisation, pipelines
- Fine-tuned DistilBERT on custom food dataset → 100% test accuracy
- Combined image + text ML pipeline: photo → food name → nutrition category

### Week 4 — LangChain + LangGraph + RAG
- LangChain: prompt templates, chains, memory, tool use
- RAG pipeline: ChromaDB vector store + OpenAI embeddings + retrieval
- LangGraph: StateGraph, nodes, edges, conditional branching, MemorySaver
- Built a 5-node Trading AI agent with conditional logic
- FastAPI with async endpoints, Pydantic models, CORS middleware

### Week 5 — React Native Web + Deployment
- React Native components, hooks, StyleSheet, navigation
- Expo web export and Vercel deployment
- Full-stack integration: frontend → Cloudflare tunnel → EC2 → Snowflake
- Debugging HTTPS/HTTP mixed content issues, CORS configuration
- Docker multi-platform builds (`--platform linux/amd64`) for M2 Mac

---

## Author

**BD Calling** — Computer Science graduate building towards AI Engineering roles.

This project was built in 5 weeks as part of a structured self-directed curriculum
covering the full AI engineering stack from cloud infrastructure to deployed ML models.

**Skills demonstrated:** AWS · Snowflake · Docker · PyTorch · TensorFlow · BERT ·
LangChain · LangGraph · FastAPI · Flask · React Native · Vercel · SQL · Python
