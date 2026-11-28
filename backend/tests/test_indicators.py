"""Indicators and score on synthetic price histories.

    cd backend && python tests/test_indicators.py
"""
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import indicators as ind  # noqa: E402

failures, total = [], [0]


def ok(cond, label):
    total[0] += 1
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        failures.append(label)


days = pd.bdate_range("2025-11-01", periods=252)
rng = np.random.default_rng(0)
noise = rng.normal(0, 0.004, len(days))
up = pd.Series(100 * np.cumprod(1 + 0.003 + noise), index=days)
down = pd.Series(100 * np.cumprod(1 - 0.003 + noise), index=days)
flat = pd.Series(100 * np.cumprod(1 + noise), index=days)

for name, series, want in [("steady rise", up, "BUY"), ("steady fall", down, "SELL"), ("flat", flat, "HOLD")]:
    i = ind.compute(series)
    s = ind.score(i, 0)
    ok(s["signal"] == want, f"{name} -> {want} (got {s['signal']}, score {s['score']})")
    ok(0 <= i["rsi14"] <= 100, f"{name}: RSI {i['rsi14']} within 0-100")
    ok(sum(f["points"] for f in s["factors"]) == s["score"] or abs(s["score"]) == 100,
       f"{name}: score is the sum of its factors")

i = ind.compute(up)
ok(i["sma20"] > i["sma50"] > i["sma200"], "rise: 20-day > 50-day > 200-day average")
ok(i["max_drawdown"] <= 0, "drawdown is never positive")
ok(ind.score(i, 1.0)["score"] > ind.score(i, -1.0)["score"], "good news raises the score, bad news lowers it")
c = ind.chart(i)
ok(len(c["dates"]) == len(c["close"]) == len(c["rsi"]) == 126, "chart has 6 months of aligned points")
ok(all(v is None or not math.isnan(v) for v in c["sma50"]), "chart values are numbers or null (valid JSON)")
try:
    ind.compute(up.iloc[:10])
    ok(False, "too little history is refused")
except ValueError:
    ok(True, "too little history is refused")

print(f"\n{total[0] - len(failures)} passed, {len(failures)} failed")
sys.exit(1 if failures else 0)
