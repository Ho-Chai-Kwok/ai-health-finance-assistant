import asyncio
import time
from functools import partial
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from limits import spend, ai_enabled
from trading_agent import run_trading_agent

app = FastAPI(title="Trading AI + Food RAG API", version="4.1.0")

class TickerRequest(BaseModel):
    ticker:    str = Field(min_length=1, max_length=10)
    thread_id: Optional[str] = "default"

class FoodQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=500)

# The watchlist runs the agent for 5 tickers (10 model calls), so it's
# cached and shared by everyone for an hour; recommendations likewise.
WATCHLIST_TTL = 3600
_watchlist_cache = {"at": 0.0, "data": None}
_watchlist_lock = asyncio.Lock()
_recommend_cache = {}

@app.get("/health")
def health():
    return {"status": "ok", "version": "4.1.0", "ai": ai_enabled()}

@app.post("/trading/analyse")
async def analyse_stock(req: TickerRequest, request: Request):
    spend(request, 2)  # sentiment + signal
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
async def get_watchlist(request: Request):
    async with _watchlist_lock:
        if _watchlist_cache["data"] and time.time() - _watchlist_cache["at"] < WATCHLIST_TTL:
            return _watchlist_cache["data"]
        spend(request, 10)
        tickers = ["AAPL", "TSLA", "NVDA", "GOOGL", "MSFT"]
        results = []
        loop    = asyncio.get_event_loop()
        for ticker in tickers:
            try:
                await asyncio.sleep(2)  # gentle on Yahoo Finance; doesn't block other requests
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
        data = {"watchlist": results}
        _watchlist_cache.update(at=time.time(), data=data)
        return data

@app.post("/food/ask")
async def ask_food(req: FoodQuestion, request: Request):
    spend(request, 1)
    from food_rag import ask_question
    return await ask_question(req.question)

@app.get("/food/recommend/{goal}")
async def recommend_food(goal: str, request: Request):
    if goal in _recommend_cache:
        return _recommend_cache[goal]
    if len(goal) > 40:
        raise HTTPException(400, "Goal too long")
    spend(request, 1)
    from food_rag import ask_question
    prompts = {
        "muscle":     "What are the best high protein foods for muscle building?",
        "weightloss": "What are the best low calorie filling foods for weight loss?",
        "energy":     "What foods give sustained energy throughout the day?",
        "fiber":      "What are the highest fiber foods for digestive health?"
    }
    question = prompts.get(goal, f"What foods are best for {goal}?")
    answer = await ask_question(question)
    if goal in prompts:
        _recommend_cache[goal] = answer
    return answer

