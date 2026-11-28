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


class LimitError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def spend_for_ip(ip: str, points: int = 1) -> None:
    """Framework-free core: raise LimitError(503 off / 429 over limit)."""
    if not ai_enabled():
        raise LimitError(503, "AI features are offline in this demo.")
    now = time.time()
    today = time.strftime("%Y-%m-%d", time.gmtime(now))
    with _lock:
        if _day["date"] != today:
            _day.update(date=today, used=0)
        hits = _by_ip[ip]
        while hits and hits[0] < now - 3600:
            hits.popleft()
        if len(hits) + points > PER_IP_PER_HOUR:
            raise LimitError(429, "You've hit this demo's hourly AI limit. Please try again later.")
        if _day["used"] + points > DAILY_LIMIT:
            raise LimitError(429, "This demo's daily AI limit has been reached. Please come back tomorrow.")
        hits.extend([now] * points)
        _day["used"] += points


def spend(request: Request, points: int = 1) -> None:
    """FastAPI routes: HTTPException 503 if AI is off, 429 over a limit."""
    try:
        spend_for_ip(client_ip(request), points)
    except LimitError as e:
        raise HTTPException(e.status, str(e))


def ip_from_headers(headers, remote_addr=None) -> str:
    """Same as client_ip, for Flask (request.headers / request.remote_addr)."""
    fwd = headers.get("x-forwarded-for", "") or headers.get("X-Forwarded-For", "")
    return fwd.split(",")[0].strip() or remote_addr or "unknown"
