"""Building blocks for a tool that calls an API at an exact time. Copy what you need. Requires: httpx[http2]."""
from __future__ import annotations

import asyncio
import random
import time
from email.utils import parsedate_to_datetime

import httpx


def client(base_url: str, **kw) -> httpx.AsyncClient:
    """One client for the whole run: its connections stay open and are used again."""
    return httpx.AsyncClient(
        base_url=base_url, http2=True, timeout=httpx.Timeout(3.0, connect=2.0),
        limits=httpx.Limits(max_connections=8, max_keepalive_connections=8, keepalive_expiry=120), **kw)


async def clock_offset(c: httpx.AsyncClient, path: str, samples: int = 12) -> tuple[float, float, float]:
    """(server time - local time, uncertainty, round trip), in seconds. The Date header has whole seconds only, so each
    answer gives a range for the offset; the ranges of several answers, spread over the second, narrow it down."""
    low, high, trips = float("-inf"), float("inf"), []
    for i in range(samples + 1):
        sent = time.time()
        r = await c.head(path)
        got = time.time()
        if i:  # the first call opens the connection
            date = parsedate_to_datetime(r.headers["date"]).timestamp()
            low, high = max(low, date - got), min(high, date + 1 - sent)
            trips.append(got - sent)
        await asyncio.sleep(0.137 + random.random() * 0.05)
    if low > high:
        raise RuntimeError("the Date headers contradict each other: several servers, or a cached answer")
    return (low + high) / 2, (high - low) / 2, sorted(trips)[len(trips) // 2]


async def wait_until(server_time: float, offset: float, uncertainty: float, trip: float) -> None:
    """Return when a request sent now arrives just after server_time (Unix time of the server), never before it. The
    three values come from clock_offset; more samples make the uncertainty, and so the delay, smaller."""
    target = server_time - offset - trip / 2 + uncertainty + 0.005
    while (left := target - time.time()) > 0:
        await asyncio.sleep(left - 0.01 if left > 0.02 else 0)


async def read(c: httpx.AsyncClient, path: str, tries: int = 5) -> httpx.Response:
    """GET with short waits between tries. 429 and 503 are obeyed; other errors of the caller are not repeated."""
    for n in range(tries):
        wait = 0.2 * 2 ** n * random.uniform(0.8, 1.2)
        try:
            r = await c.get(path)
            if r.status_code not in (429, 500, 502, 503, 504):
                r.raise_for_status()
                return r
            after = r.headers.get("retry-after", "")
            wait = float(after) if after.isdigit() else wait
        except httpx.TransportError:
            pass
        if n + 1 < tries:
            await asyncio.sleep(wait)
    raise RuntimeError(f"no answer from {path} after {tries} tries")


async def write_once(c: httpx.AsyncClient, path: str, body: dict, key: str, find) -> dict:
    """POST that never runs twice by accident. `find(key)` looks the order up, returning it or None. It is asked after a
    failure whose outcome is unknown; only when there is no order does the caller decide about another try."""
    try:
        r = await c.post(path, json=body, headers={"Idempotency-Key": key})
        if r.status_code < 500:
            r.raise_for_status()
            return r.json()
    except httpx.TransportError:
        pass
    found = await find(key)
    if found is None:
        raise RuntimeError("the outcome is unknown and no order was found: check before another try")
    return found
