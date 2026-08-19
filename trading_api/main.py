import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uvicorn
import time 
from trading_agent import run_trading_agent

app = FastAPI(title="Trading AI + Food RAG API", version="4.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

class TickerRequest(BaseModel):
    ticker:    str
    thread_id: Optional[str] = "default"

class FoodQuestion(BaseModel):
    question: str

@app.get("/health")
def health():
    return {"status": "ok", "version": "4.0.0"}

import asyncio
from functools import partial

@app.post("/trading/analyse")
async def analyse_stock(req: TickerRequest):
    loop   = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,
        partial(run_trading_agent, req.ticker, req.thread_id)
    )
    return {
        "ticker":     result.get("ticker", req.ticker),
        "signal":     result.get("signal", "HOLD"),
        "confidence": result.get("confidence", 0.5),
        "risk_level": result.get("risk_level", "UNKNOWN"),
        "sentiment":  result.get("sentiment", "NEUTRAL"),
        "reasoning":  result.get("reasoning", ""),
        "price":      result.get("price_data", {}).get("current_price", 0)
    }

@app.get("/trading/watchlist")
async def get_watchlist():
    import time
    tickers = ["AAPL", "TSLA", "NVDA", "GOOGL", "MSFT"]
    results = []
    loop    = asyncio.get_event_loop()
    for ticker in tickers:
        try:
            time.sleep(2)
            result = await loop.run_in_executor(
                None,
                partial(run_trading_agent, ticker)
            )
            results.append({
                "ticker":     ticker,
                "signal":     result.get("signal", "HOLD"),
                "confidence": result.get("confidence", 0.5),
                "price":      result.get("price_data", {}).get("current_price", 0)
            })
        except Exception as e:
            print(f"Watchlist error {ticker}: {e}")
            results.append({"ticker": ticker, "signal": "HOLD", "confidence": 0.5, "price": 0})
    return {"watchlist": results}

@app.post("/food/ask")
async def ask_food(req: FoodQuestion):
    from food_rag import ask_question
    return await ask_question(req.question)

@app.get("/food/recommend/{goal}")
async def recommend_food(goal: str):
    from food_rag import ask_question
    prompts = {
        "muscle":     "What are the best high protein foods for muscle building?",
        "weightloss": "What are the best low calorie filling foods for weight loss?",
        "energy":     "What foods give sustained energy throughout the day?",
        "fiber":      "What are the highest fiber foods for digestive health?"
    }
    question = prompts.get(goal, f"What foods are best for {goal}?")
    return await ask_question(question)

if __name__ == '__main__':
    uvicorn.run(app, host="0.0.0.0", port=8000)