"""Spending guard for the public demo: every OpenAI-backed request costs
'points', limited per visitor (by IP) per hour and across everyone per
day. Both are in-memory, so they reset when the Space restarts — enough to
stop one visitor or a bot from running up the OpenAI bill.

AI_PER_IP_PER_HOUR (default 30) and AI_DAILY_LIMIT (default 400) override
the defaults.
"""
import os
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

PER_IP_PER_HOUR = int(os.environ.get("AI_PER_IP_PER_HOUR", "30"))
DAILY_LIMIT = int(os.environ.get("AI_DAILY_LIMIT", "400"))

_lock = threading.Lock()
_by_ip = defaultdict(deque)  # ip -> timestamps of points spent
_day = {"date": None, "used": 0}


def client_ip(request: Request) -> str:
    # Hugging Face (and most proxies) put the real client first.
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or (request.client.host if request.client else "unknown")


def ai_enabled() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def spend(request: Request, points: int = 1) -> None:
    """Raise 503 if AI is off, 429 if this request would go over a limit."""
    if not ai_enabled():
        raise HTTPException(503, "AI features are offline in this demo.")
    now = time.time()
    today = time.strftime("%Y-%m-%d", time.gmtime(now))
    ip = client_ip(request)
    with _lock:
        if _day["date"] != today:
            _day.update(date=today, used=0)
        hits = _by_ip[ip]
        while hits and hits[0] < now - 3600:
            hits.popleft()
        if len(hits) + points > PER_IP_PER_HOUR:
            raise HTTPException(429, "You've hit this demo's hourly AI limit. Please try again later.")
        if _day["used"] + points > DAILY_LIMIT:
            raise HTTPException(429, "This demo's daily AI limit has been reached. Please come back tomorrow.")
        hits.extend([now] * points)
        _day["used"] += points
