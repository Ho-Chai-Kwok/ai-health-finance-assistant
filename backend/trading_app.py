import asyncio
import os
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
    thread_id: Optional[str] = None  # ignored; kept so old clients still work

class FoodQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=500)

# The watchlist runs the agent for 5 tickers (10 model calls), so it's
# cached and shared by everyone for an hour; recommendations likewise.
WATCHLIST_TTL = int(os.environ.get("WATCHLIST_TTL", "3600"))
_watchlist_cache = {"at": 0.0, "data": None, "refreshing": False}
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
        partial(run_trading_agent, req.ticker.upper().strip())
    )
    return {
        "ticker":     result.get("ticker", req.ticker),
        "signal":     result.get("signal", "HOLD"),
        "confidence": result.get("confidence", 0.5),
        "risk_level": result.get("risk_level", "UNKNOWN"),
        "sentiment":  result.get("sentiment", "NEUTRAL"),
        "reasoning":  result.get("reasoning", ""),
        "price":      result.get("price_data", {}).get("current_price", 0),
        "score":      result.get("score", 0),
        "factors":    result.get("factors", []),
        "indicators": result.get("indicators", {}),
        "chart":      result.get("chart", {}),
    }

WATCHLIST = ["AAPL", "TSLA", "NVDA", "GOOGL", "MSFT"]


async def _build_watchlist():
    """Run the agent for every ticker in parallel (lightly staggered for
    Yahoo), not one after another: ~8 s instead of ~1 minute."""
    loop = asyncio.get_event_loop()

    async def one(ticker, delay):
        await asyncio.sleep(delay)
        try:
            result = await loop.run_in_executor(None, partial(run_trading_agent, ticker))
            return {
                "ticker":     ticker,
                "signal":     result.get("signal", "HOLD"),
                "confidence": result.get("confidence", 0.5),
                "price":      result.get("price_data", {}).get("current_price", 0),
                "score":      result.get("score", 0),
                "change_1m":  result.get("indicators", {}).get("change_1m"),
            }
        except Exception as e:
            print(f"Watchlist error {ticker}: {e}")
            return {"ticker": ticker, "signal": "HOLD", "confidence": 0.5, "price": 0}

    results = await asyncio.gather(*(one(t, i * 0.3) for i, t in enumerate(WATCHLIST)))
    data = {"watchlist": list(results), "updated_at": time.time()}
    _watchlist_cache.update(at=time.time(), data=data)
    return data


async def _refresh_in_background():
    try:
        await _build_watchlist()
    finally:
        _watchlist_cache["refreshing"] = False


@app.get("/trading/watchlist")
async def get_watchlist(request: Request):
    cached = _watchlist_cache["data"]
    age = time.time() - _watchlist_cache["at"]
    if cached and age < WATCHLIST_TTL:
        return cached
    if cached:
        # Stale: answer instantly with the last list, refresh behind it.
        if not _watchlist_cache.get("refreshing"):
            try:
                spend(request, 10)
                _watchlist_cache["refreshing"] = True
                asyncio.get_event_loop().create_task(_refresh_in_background())
            except HTTPException:
                pass  # over the AI limit: keep serving the last list
        return cached
    async with _watchlist_lock:  # first ever load: build it once
        if _watchlist_cache["data"]:
            return _watchlist_cache["data"]
        spend(request, 10)
        return await _build_watchlist()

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

