import json
import operator
import time
from typing import TypedDict, Annotated

import yfinance as yf
from langchain_openai import ChatOpenAI
from langchain_community.tools import DuckDuckGoSearchRun
from langgraph.graph import StateGraph, END

import indicators

import os

# Created on first use, so the server still starts (and the food features
# still work) when no OPENAI_API_KEY is configured.
_llm = None


def get_llm():
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), temperature=0)
    return _llm


search = DuckDuckGoSearchRun()

class TradingState(TypedDict):
    ticker:          str
    price_data:      dict
    indicators:      dict
    chart:           dict
    factors:         list
    score:           int
    news:            str
    sentiment:       str
    sentiment_score: float
    risk_level:      str
    signal:          str
    confidence:      float
    reasoning:       str
    should_trade:    bool
    messages:        Annotated[list, operator.add]

# Yahoo rate-limits shared cloud IPs, so each ticker's prices are reused
# for 15 minutes, and a failed fetch is retried once after a pause.
_PRICE_TTL = 900
_price_cache = {}


def fetch_price(state):
    """A year of daily closes -> indicators (indicators.py) and chart data.
    History only: avoids the rate-limited stock.info call."""
    cached = _price_cache.get(state["ticker"])
    if cached and time.time() - cached[0] < _PRICE_TTL:
        return {**cached[1], "messages": ["price_cached"]}
    try:
        stock = yf.Ticker(state["ticker"])
        try:
            hist = stock.history(period="1y")
        except Exception as e:  # e.g. YFRateLimitError
            print("PRICE RETRY:", e)
            hist = None
        if hist is None or hist.empty:
            time.sleep(3)
            hist = stock.history(period="1y")
        if hist.empty:
            raise ValueError("No history data")

        ind = indicators.compute(hist["Close"])
        out = {
            "price_data": {
                "current_price": ind["price"],
                "52w_high":      ind["high_52w"],
                "52w_low":       ind["low_52w"],
                "30d_change":    ind["change_1m"],
                "volatility":    ind["volatility"],
            },
            "indicators": indicators.public(ind),
            "chart":      indicators.chart(ind),
        }
        _price_cache[state["ticker"]] = (time.time(), out)
        return {**out, "messages": ["price_ok"]}

    except Exception as e:
        print("PRICE ERROR:", e)
        return {
            "price_data": {"current_price": 0, "52w_high": 0, "52w_low": 0, "30d_change": 0, "volatility": 0},
            "indicators": {}, "chart": {},
            "messages": ["price_fail"]
        }

def fetch_news_node(state):
    try:
        news = search.run(f"{state['ticker']} stock news")
    except:
        news = "No news available"
    return {"news": news[:1200], "messages": ["news_ok"]}

def sentiment_node(state):
    try:
        res  = get_llm().invoke(f"""Rate the market sentiment of this news about {state['ticker']}.
Reply with JSON only: {{"score": <number from -1 (very negative) to 1 (very positive)>, "label": "<POSITIVE|NEUTRAL|NEGATIVE>"}}
News: {state['news'][:1000]}""")
        data = json.loads(res.content.replace("```json","").replace("```","").strip())
        return {
            "sentiment":       data.get("label", "NEUTRAL"),
            "sentiment_score": float(data.get("score", 0)),
            "messages":        ["sentiment_ok"]
        }
    except Exception as e:
        print("SENTIMENT ERROR:", e)
        return {"sentiment": "NEUTRAL", "sentiment_score": 0.0, "messages": ["sentiment_fail"]}

def score_node(state):
    """Transparent, rule-based score from the indicators + news sentiment."""
    result = indicators.score(state["indicators"], state.get("sentiment_score", 0))
    return {"score": result["score"], "factors": result["factors"], "signal": result["signal"],
            "confidence": result["confidence"], "risk_level": result["risk_level"],
            "messages": ["score_ok"]}

def route(state):
    # No real price: don't let the model invent a signal from $0.
    if not state["price_data"].get("current_price"):
        return "skip"
    return "explain"

def skip_node(state):
    if not state["price_data"].get("current_price"):
        return {"signal": "HOLD", "confidence": 0.0,
                "reasoning": "Live market data is unavailable right now, so no signal was generated. Please try again in a few minutes.",
                "should_trade": False}
    return {"signal": "HOLD", "confidence": 0.3,
            "reasoning": "No signal", "should_trade": False}

def explain_node(state):
    """The model explains the score; it doesn't pick the signal (the points
    do), so one confident-sounding paragraph can't override the evidence."""
    ind = state["indicators"]
    factors = "\n".join(f"{x['points']:+d}  {x['factor']}: {x['detail']}" for x in state["factors"])
    try:
        res = get_llm().invoke(f"""You explain a rule-based stock signal to a beginner investor.

Ticker: {state['ticker']}  Price: ${ind.get('price')}
Signal: {state['signal']} (score {state['score']} on -100..100; BUY >= 25, SELL <= -25)
Risk: {state['risk_level']} (annualised volatility {ind.get('volatility')}%, max drawdown {ind.get('max_drawdown')}%)
RSI {ind.get('rsi14')}, MACD histogram {ind.get('macd_hist')}, 1m {ind.get('change_1m')}%, 3m {ind.get('change_3m')}%, 6m {ind.get('change_6m')}%
52-week range ${ind.get('low_52w')} - ${ind.get('high_52w')}
Score breakdown:
{factors}
News: {state['news'][:500]}

Reply with JSON only:
{{"reasoning": "<2-4 sentences explaining why the score came out this way, citing the biggest factors>",
  "bull_case": "<one sentence>", "bear_case": "<one sentence>",
  "target_price": <a plausible 3-month price>}}""")
        data = json.loads(res.content.replace("```json","").replace("```","").strip())
    except Exception as e:
        print("EXPLAIN ERROR:", e)
        data = {}

    reasoning = f"""Signal: {state['signal']} ({state['confidence']:.0%} confidence, score {state['score']:+d})

{data.get('reasoning') or 'Based on the score breakdown below.'}

Bull case: {data.get('bull_case', '-')}
Bear case: {data.get('bear_case', '-')}
Target price: ${data.get('target_price', 'N/A')}"""
    return {"reasoning": reasoning, "should_trade": state["signal"] != "HOLD"}

# Build graph: price -> news -> sentiment -> score -> explain (or skip)
graph = StateGraph(TradingState)
graph.add_node("price_node",     fetch_price)
graph.add_node("news_node",      fetch_news_node)
graph.add_node("sentiment_node", sentiment_node)
graph.add_node("score_node",     score_node)
graph.add_node("explain_node",   explain_node)
graph.add_node("skip_node",      skip_node)

graph.set_entry_point("price_node")
graph.add_edge("price_node",     "news_node")
graph.add_edge("news_node",      "sentiment_node")
graph.add_edge("sentiment_node", "score_node")
graph.add_conditional_edges("score_node", route,
    {"explain": "explain_node", "skip": "skip_node"})
graph.add_edge("explain_node", END)
graph.add_edge("skip_node",    END)

# No checkpointer: each analysis is independent. (A shared MemorySaver
# thread let concurrent requests step on each other and grew forever.)
agent = graph.compile()

def run_trading_agent(ticker: str, thread_id: str = None):
    return agent.invoke({
        "ticker": ticker, "price_data": {}, "indicators": {}, "chart": {},
        "factors": [], "score": 0, "news": "",
        "sentiment": "", "sentiment_score": 0.0,
        "risk_level": "", "signal": "", "confidence": 0.0,
        "reasoning": "", "should_trade": False, "messages": []
    })