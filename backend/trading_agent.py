import json
import operator
import time
from typing import TypedDict, Annotated

import yfinance as yf
from langchain_openai import ChatOpenAI
from langchain_community.tools import DuckDuckGoSearchRun
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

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
    """Use history only — avoids the rate-limited stock.info call"""
    cached = _price_cache.get(state["ticker"])
    if cached and time.time() - cached[0] < _PRICE_TTL:
        return {"price_data": cached[1], "messages": ["price_cached"]}
    try:
        stock = yf.Ticker(state["ticker"])
        try:
            hist = stock.history(period="30d")
        except Exception as e:  # e.g. YFRateLimitError
            print("PRICE RETRY:", e)
            hist = None
        if hist is None or hist.empty:
            time.sleep(3)
            hist = stock.history(period="30d")

        if hist.empty:
            raise ValueError("No history data")

        current = float(hist["Close"].iloc[-1])
        start   = float(hist["Close"].iloc[0])
        high    = float(hist["Close"].max())
        low     = float(hist["Close"].min())
        change  = ((current - start) / start) * 100 if start > 0 else 0
        vol     = float(hist["Close"].pct_change().std() * 100)

        price_data = {
            "current_price": round(current, 2),
            "52w_high":      round(high, 2),
            "52w_low":       round(low, 2),
            "30d_change":    round(change, 2),
            "volatility":    round(vol, 2),
        }
        _price_cache[state["ticker"]] = (time.time(), price_data)
        return {"price_data": price_data, "messages": ["price_ok"]}

    except Exception as e:
        print("PRICE ERROR:", e)
        return {
            "price_data": {
                "current_price": 0,
                "52w_high":      0,
                "52w_low":       0,
                "30d_change":    0,
                "volatility":    0,
            },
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
        res  = get_llm().invoke(f"""Return ONLY JSON: {{"score":0.1,"label":"NEUTRAL"}}
Text: {state['news'][:1000]}""")
        data = json.loads(res.content.replace("```json","").replace("```","").strip())
        return {
            "sentiment":       data.get("label", "NEUTRAL"),
            "sentiment_score": float(data.get("score", 0)),
            "messages":        ["sentiment_ok"]
        }
    except Exception as e:
        print("SENTIMENT ERROR:", e)
        return {"sentiment": "NEUTRAL", "sentiment_score": 0.0, "messages": ["sentiment_fail"]}

def risk_node(state):
    d     = state["price_data"]
    price = d["current_price"]
    high  = d["52w_high"]
    low   = d["52w_low"]
    pos   = 0.5 if high <= low else (price - low) / (high - low)
    vol   = d["volatility"]
    risk  = "HIGH" if pos > 0.85 or vol > 5 else "MEDIUM" if pos > 0.5 else "LOW"
    return {"risk_level": risk, "messages": ["risk_ok"]}

def route(state):
    # No real price: don't let the model invent a signal from $0.
    if not state["price_data"].get("current_price"):
        return "skip"
    if state["risk_level"] == "HIGH" and state["sentiment_score"] < 0:
        return "skip"
    return "signal"

def skip_node(state):
    if not state["price_data"].get("current_price"):
        return {"signal": "HOLD", "confidence": 0.0,
                "reasoning": "Live market data is unavailable right now, so no signal was generated. Please try again in a few minutes.",
                "should_trade": False}
    return {"signal": "HOLD", "confidence": 0.3,
            "reasoning": "Risk too high", "should_trade": False}

def signal_node(state):
    try:
        res = get_llm().invoke(f"""Analyse this stock and return JSON only.

Ticker: {state['ticker']}
Price: ${state['price_data']['current_price']}
30d change: {state['price_data']['30d_change']}%
Risk: {state['risk_level']}
Sentiment: {state['sentiment']} (score: {state['sentiment_score']})
News: {state['news'][:600]}

Return this exact JSON:
{{
  "signal": "BUY",
  "confidence": 0.75,
  "reasoning": "Detailed paragraph explaining the signal based on price, sentiment and risk",
  "bull_case": "Why this could go up",
  "bear_case": "Why this could go down",
  "target_price": 200.00
}}""")

        content = res.content.replace("```json","").replace("```","").strip()
        data    = json.loads(content)

        reasoning = f"""Signal: {data.get('signal','HOLD')} ({data.get('confidence',0.5):.0%} confidence)

{data.get('reasoning','')}

Bull case: {data.get('bull_case','')}
Bear case: {data.get('bear_case','')}
Target price: ${data.get('target_price', 'N/A')}"""

        return {
            "signal":       data.get("signal", "HOLD"),
            "confidence":   data.get("confidence", 0.5),
            "reasoning":    reasoning,
            "should_trade": True
        }
    except Exception as e:
        print("SIGNAL ERROR:", e)
        return {
            "signal":       "HOLD",
            "confidence":   0.5,
            "reasoning":    "Analysis unavailable — please try again",
            "should_trade": False
        }
    
# Build graph
graph = StateGraph(TradingState)
graph.add_node("price_node",     fetch_price)
graph.add_node("news_node",      fetch_news_node)
graph.add_node("sentiment_node", sentiment_node)
graph.add_node("risk_node",      risk_node)
graph.add_node("signal_node",    signal_node)
graph.add_node("skip_node",      skip_node)

graph.set_entry_point("price_node")
graph.add_edge("price_node",     "news_node")
graph.add_edge("news_node",      "sentiment_node")
graph.add_edge("sentiment_node", "risk_node")
graph.add_conditional_edges("risk_node", route,
    {"signal": "signal_node", "skip": "skip_node"})
graph.add_edge("signal_node", END)
graph.add_edge("skip_node",   END)

agent = graph.compile(checkpointer=MemorySaver())

def run_trading_agent(ticker: str, thread_id: str = "default"):
    config = {"configurable": {"thread_id": thread_id}}
    return agent.invoke({
        "ticker": ticker, "price_data": {}, "news": "",
        "sentiment": "", "sentiment_score": 0.0,
        "risk_level": "", "signal": "", "confidence": 0.0,
        "reasoning": "", "should_trade": False, "messages": []
    }, config=config)