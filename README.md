# FoodAI — AI Nutrition & Trading Assistant

> A full-stack AI application combining computer vision, NLP, and LLM agents
> to analyse food nutrition and generate stock trading signals.
> Built in 5 weeks as part of a self-directed AI engineering curriculum.

**🌐 Live Demo:** https://food-ubny1oyrn-kwokhochai1-6781s-projects.vercel.app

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
- **LangGraph** multi-node agent autonomously analyses any stock ticker
- Fetches **live price history** (yfinance) + **web news** (DuckDuckGo) in parallel
- GPT-3.5 powered **sentiment analysis** → risk assessment → signal generation
- Generates **BUY / HOLD / SELL** signals with detailed AI reasoning
- Conditional logic — skips trade if HIGH risk + negative sentiment
- Pre-loaded watchlist: **AAPL, TSLA, NVDA, GOOGL, MSFT**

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
│    Docker on EC2     │  │      Docker on EC2        │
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
[Node 1] fetch_price  → 30-day history via yfinance
        ↓
[Node 2] fetch_news   → DuckDuckGo web search
        ↓
[Node 3] sentiment    → GPT-3.5 scores -1.0 to +1.0
        ↓
[Node 4] risk_node    → HIGH / MEDIUM / LOW
        ↓
[Conditional] HIGH risk + negative sentiment → skip_node (HOLD)
        ↓
[Node 5] signal_node  → BUY / HOLD / SELL + reasoning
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
git clone https://github.com/yourusername/FOODAPI.git
cd FOODAPI
```

### 2. Set up Snowflake

Run these in your Snowflake worksheet:

```sql
USE ROLE ACCOUNTADMIN;

CREATE DATABASE IF NOT EXISTS FOOD_DB;
CREATE SCHEMA IF NOT EXISTS FOOD_DB.RAW;
CREATE SCHEMA IF NOT EXISTS FOOD_DB.CLEAN;

CREATE WAREHOUSE IF NOT EXISTS FOOD_WH
  WAREHOUSE_SIZE = 'X-SMALL'
  AUTO_SUSPEND   = 60
  AUTO_RESUME    = TRUE;

CREATE OR REPLACE TABLE FOOD_DB.RAW.USDA_FOODS (
    name         VARCHAR(200),
    calories     FLOAT,
    total_fat    FLOAT,
    protein      FLOAT,
    carbohydrate FLOAT,
    fiber        FLOAT,
    sugars       FLOAT
);
```

Upload `food.csv` to S3 and run:

```sql
COPY INTO FOOD_DB.RAW.USDA_FOODS
FROM @S3_STAGE/food.csv
FILE_FORMAT = (TYPE='CSV' SKIP_HEADER=1 FIELD_OPTIONALLY_ENCLOSED_BY='"')
ON_ERROR = 'CONTINUE';
```

### 3. Run the Food API

```bash
cd food_api
pip install -r requirements.txt

export SNOWFLAKE_ACCOUNT=your_account.eu-west-2.aws
export SNOWFLAKE_USER=your_user
export SNOWFLAKE_PASSWORD=your_password

python app.py
# ✅ Running on http://localhost:5001
```

Test:
```bash
curl http://localhost:5001/health
curl http://localhost:5001/food/chicken
curl -X POST http://localhost:5001/predict/image \
  -F 'image=@/path/to/food_photo.jpg'
```

### 4. Run the Trading API

```bash
cd trading_api
pip install -r requirements.txt

export OPENAI_API_KEY=sk-your-key
export SNOWFLAKE_ACCOUNT=your_account.eu-west-2.aws
export SNOWFLAKE_USER=your_user
export SNOWFLAKE_PASSWORD=your_password

python main.py
# ✅ Running on http://localhost:8000
```

Test:
```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/trading/analyse \
  -H 'Content-Type: application/json' \
  -d '{"ticker": "AAPL"}'

curl -X POST http://localhost:8000/food/ask \
  -H 'Content-Type: application/json' \
  -d '{"question": "high protein foods for muscle building"}'
```

### 5. Run the Frontend

```bash
cd fronend
npm install

# Update API URLs in services/foodApi.js and services/tradingApi.js
# const EC2_URL = 'http://localhost:5001'
# const TRADING_URL = 'http://localhost:8000'

npx expo start --web
# ✅ Opens at http://localhost:8081
```

---

## Deployment

### Docker Images

```bash
# Food API (linux/amd64 for EC2)
cd food_api
docker buildx build \
  --platform linux/amd64 \
  -t yourusername/food-app:latest \
  --push .

# Trading API
cd trading_api
docker buildx build \
  --platform linux/amd64 \
  -t yourusername/trading-api:latest \
  --push .
```

### EC2 Deployment

```bash
# SSH into EC2
ssh -i your-key.pem ubuntu@YOUR_EC2_IP

# Run Food API
sudo docker run -d \
  -p 5001:5001 \
  --name food-app \
  --restart unless-stopped \
  -m 2g \
  -e SNOWFLAKE_ACCOUNT=your_account \
  -e SNOWFLAKE_USER=your_user \
  -e SNOWFLAKE_PASSWORD=your_password \
  yourusername/food-app:latest

# Run Trading API
sudo docker run -d \
  -p 8000:8000 \
  --name trading-api \
  --restart unless-stopped \
  -e OPENAI_API_KEY=your_key \
  -e SNOWFLAKE_ACCOUNT=your_account \
  -e SNOWFLAKE_USER=your_user \
  -e SNOWFLAKE_PASSWORD=your_password \
  yourusername/trading-api:latest

# Expose via HTTPS (Cloudflare Tunnel)
cloudflared tunnel --url http://localhost:5001 &
cloudflared tunnel --url http://localhost:8000 &
```

### Vercel Deployment

```bash
cd fronend

# Update API URLs to Cloudflare tunnel URLs
# services/foodApi.js  → EC2_URL = 'https://your-tunnel.trycloudflare.com'
# services/tradingApi.js → TRADING_URL = 'https://your-tunnel.trycloudflare.com'

npx expo export --platform web
cd dist
vercel --prod
```

---

## Project Structure

```
FOODAPI/
│
├── food_api/                    # Flask ML API (port 5001)
│   ├── app.py                   # Routes: /health /food /predict /analyse /history
│   ├── ml_predictor.py          # Food-101 + DistilBERT inference
│   ├── food_bert_model/         # Fine-tuned DistilBERT weights
│   │   ├── config.json
│   │   ├── model.safetensors
│   │   ├── tokenizer.json
│   │   └── tokenizer_config.json
│   ├── requirements.txt
│   └── Dockerfile
│
├── trading_api/                 # FastAPI Trading Agent (port 8000)
│   ├── main.py                  # Routes: /trading/analyse /watchlist /food/ask
│   ├── trading_agent.py         # LangGraph 5-node trading agent
│   ├── food_rag.py              # ChromaDB RAG pipeline
│   ├── requirements.txt
│   └── Dockerfile
│
├── fronend/                     # React Native Web (Expo)
│   ├── App.js                   # Navigation container + tab bar
│   ├── app.json                 # Expo config
│   ├── package.json
│   ├── screens/
│   │   ├── HomeScreen.js        # Dashboard: API status + today's nutrition
│   │   ├── ScanScreen.js        # Food photo upload + ML prediction
│   │   ├── MealLogScreen.js     # Food search + meal history
│   │   ├── TradingScreen.js     # Stock signals + watchlist
│   │   └── ChatScreen.js        # RAG nutrition Q&A chat
│   ├── components/
│   │   ├── MacroCard.js         # Reusable nutrition display
│   │   ├── SignalBadge.js       # BUY/HOLD/SELL badge
│   │   └── LoadingSpinner.js    # Loading state
│   ├── services/
│   │   ├── foodApi.js           # Food API calls
│   │   └── tradingApi.js        # Trading API calls
│   └── constants/
│       └── colors.js            # Theme colours
│
├── docker-compose.yml           # Run both APIs together
└── README.md
```

---

## API Reference

### Food API (port 5001)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/food/<name>` | Look up food nutrition |
| POST | `/predict/image` | Classify food photo |
| POST | `/analyse` | Analyse meal + log to Snowflake |
| GET | `/history` | Get meal history |

**Example — analyse a meal:**
```bash
curl -X POST http://localhost:5001/analyse \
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

### Trading API (port 8000)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/trading/analyse` | Run Trading AI on a ticker |
| GET | `/trading/watchlist` | Analyse AAPL, TSLA, NVDA, GOOGL, MSFT |
| POST | `/food/ask` | Ask a nutrition question (RAG) |
| GET | `/food/recommend/<goal>` | Food recommendations by goal |

**Example — analyse a stock:**
```bash
curl -X POST http://localhost:8000/trading/analyse \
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
| Food scanner disabled on live demo | ML models require 2GB+ RAM, EC2 free tier = 1GB | Run locally with `python app.py` |
| Cloudflare tunnel URLs change on restart | Free tier generates random URLs | Update `foodApi.js` + `tradingApi.js` and redeploy |
| Yahoo Finance rate limits on EC2 | EC2 IPs are known server IPs | Uses 30-day history instead of real-time quote |
| Trading watchlist takes ~30s to load | Sequential requests with delays to avoid rate limiting | Refresh manually when needed |
| RAG loads on first chat message | ChromaDB initialises on first request | First message ~10s, subsequent messages instant |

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
