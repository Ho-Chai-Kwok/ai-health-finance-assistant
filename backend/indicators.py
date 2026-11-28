"""Technical indicators and a transparent stock score.

Pure pandas, no network or AI, so it's fast and unit-testable. The agent
feeds it a year of daily closes; it returns the indicators, a points
breakdown (every factor that moved the score and why), a BUY / HOLD /
SELL signal from the total, a risk level, and chart series.

Educational demo, not financial advice.
"""
import math

import pandas as pd

BUY_AT = 25    # total score at or above -> BUY
SELL_AT = -25  # at or below -> SELL


def _r(x, n=2):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), n)


def rsi(close, period=14):
    """Wilder's RSI (0-100)."""
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = gain / loss.replace(0, float("nan"))
    out = 100 - 100 / (1 + rs)
    return out.where(loss != 0, 100.0)


def macd(close, fast=12, slow=26, signal=9):
    line = close.ewm(span=fast, adjust=False).mean() - close.ewm(span=slow, adjust=False).mean()
    sig = line.ewm(span=signal, adjust=False).mean()
    return line, sig, line - sig


def _pct(a, b):
    return (a - b) / b * 100 if b else 0.0


def compute(close: pd.Series):
    """Indicators from a series of daily closes (oldest first, >= ~60 days)."""
    close = close.dropna().astype(float)
    if len(close) < 30:
        raise ValueError("Not enough price history")
    price = close.iloc[-1]
    sma20 = close.rolling(20).mean()
    sma50 = close.rolling(50).mean()
    sma200 = close.rolling(200).mean()
    r = rsi(close)
    m_line, m_sig, m_hist = macd(close)
    rets = close.pct_change().dropna()
    last_year = close.iloc[-252:]
    last_6m = close.iloc[-126:]
    peak = last_6m.cummax()
    drawdown = ((last_6m - peak) / peak).min() * 100

    def ago(days):
        return close.iloc[-days - 1] if len(close) > days else close.iloc[0]

    hi, lo = last_year.max(), last_year.min()
    return {
        "price":          _r(price),
        "change_1m":      _r(_pct(price, ago(21)), 1),
        "change_3m":      _r(_pct(price, ago(63)), 1),
        "change_6m":      _r(_pct(price, ago(126)), 1),
        "high_52w":       _r(hi),
        "low_52w":        _r(lo),
        "range_position": _r((price - lo) / (hi - lo) if hi > lo else 0.5),
        "sma20":          _r(sma20.iloc[-1]),
        "sma50":          _r(sma50.iloc[-1]),
        "sma200":         _r(sma200.iloc[-1]) if len(close) >= 200 else None,
        "rsi14":          _r(r.iloc[-1], 1),
        "macd":           _r(m_line.iloc[-1], 3),
        "macd_signal":    _r(m_sig.iloc[-1], 3),
        "macd_hist":      _r(m_hist.iloc[-1], 3),
        "macd_hist_prev": _r(m_hist.iloc[-6], 3) if len(m_hist) > 6 else None,
        "volatility":     _r(rets.iloc[-126:].std() * math.sqrt(252) * 100, 1),  # annualised %
        "max_drawdown":   _r(drawdown, 1),  # worst fall from a peak, last 6 months, %
        "_series": {"close": close, "sma20": sma20, "sma50": sma50, "rsi": r},
    }


def score(ind, sentiment_score=0.0):
    """Points per factor (+ bullish, - bearish), total, signal, confidence, risk."""
    f = []

    def add(name, points, detail):
        if points:
            f.append({"factor": name, "points": points, "detail": detail})

    p, s20, s50, s200 = ind["price"], ind["sma20"], ind["sma50"], ind["sma200"]
    # Trend
    if s50:
        add("Trend vs 50-day average", 15 if p > s50 else -15,
            f"Price {'above' if p > s50 else 'below'} its 50-day average (${s50})")
    if s20 and s50:
        add("Short vs medium trend", 10 if s20 > s50 else -10,
            f"20-day average {'above' if s20 > s50 else 'below'} the 50-day")
    if s200:
        add("Long-term trend", 10 if p > s200 else -10,
            f"Price {'above' if p > s200 else 'below'} its 200-day average (${s200})")
    # Momentum
    c3, c1 = ind["change_3m"], ind["change_1m"]
    add("3-month momentum", 10 if c3 > 10 else -10 if c3 < -10 else 0, f"{c3:+.1f}% over 3 months")
    add("1-month momentum", 5 if c1 > 5 else -5 if c1 < -5 else 0, f"{c1:+.1f}% over 1 month")
    # RSI: stretched either way
    r = ind["rsi14"]
    if r is not None:
        add("RSI", 10 if r < 30 else -10 if r > 70 else 0,
            f"RSI {r:.0f}: {'oversold, rebound potential' if r < 30 else 'overbought, stretched' if r > 70 else 'neutral'}")
    # MACD
    h, hp = ind["macd_hist"], ind["macd_hist_prev"]
    if h is not None:
        add("MACD", 8 if h > 0 else -8, f"MACD {'above' if h > 0 else 'below'} its signal line")
        if hp is not None and (h > 0) != (hp > 0):
            add("MACD crossover", 5 if h > 0 else -5, f"Fresh {'bullish' if h > 0 else 'bearish'} crossover this week")
    # Where in the 52-week range
    pos = ind["range_position"]
    if pos is not None:
        if pos > 0.9 and (r or 0) > 65:
            add("Near 52-week high", -5, "Close to its 52-week high while momentum is stretched")
        elif pos < 0.1:
            add("Near 52-week low", -5, "Close to its 52-week low")
    # Risk
    vol, dd = ind["volatility"], ind["max_drawdown"]
    if vol is not None and vol > 60:
        add("High volatility", -5, f"Annualised volatility {vol:.0f}%")
    if dd is not None and dd < -30:
        add("Deep drawdown", -5, f"Fell {abs(dd):.0f}% from a peak in the last 6 months")
    # News sentiment (-1..1 -> -20..20)
    sent = max(-1.0, min(1.0, float(sentiment_score or 0)))
    add("News sentiment", round(sent * 20), f"Sentiment score {sent:+.2f}")

    total = max(-100, min(100, sum(x["points"] for x in f)))
    signal = "BUY" if total >= BUY_AT else "SELL" if total <= SELL_AT else "HOLD"
    confidence = round(min(0.95, 0.5 + abs(total) / 100), 2) if signal != "HOLD" else round(0.5 + (25 - abs(total)) / 100, 2)
    risk = ("HIGH" if (vol or 0) > 55 or (dd or 0) < -35
            else "MEDIUM" if (vol or 0) > 30 or (dd or 0) < -20 else "LOW")
    return {"score": total, "signal": signal, "confidence": confidence, "risk_level": risk,
            "factors": sorted(f, key=lambda x: -abs(x["points"]))}


def chart(ind, days=126):
    """Last ~6 months for the app's charts (dates as YYYY-MM-DD)."""
    s = ind["_series"]
    close = s["close"].iloc[-days:]
    idx = close.index

    def vals(series):
        return [_r(v) for v in series.reindex(idx)]

    return {
        "dates": [d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d) for d in idx],
        "close": vals(close), "sma20": vals(s["sma20"]), "sma50": vals(s["sma50"]),
        "rsi": [_r(v, 1) for v in s["rsi"].reindex(idx)],
    }


def public(ind):
    """Indicators without the internal series, for JSON."""
    return {k: v for k, v in ind.items() if not k.startswith("_")}
