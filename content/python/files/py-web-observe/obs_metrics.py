# 2.2 Observability for Python web services: logs, metrics, traces, load
# Example "obs_metrics" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Counters and histograms for a FastAPI app, the text that Prometheus reads, and what a mean hides.
# pip install "fastapi[standard]" httpx prometheus-client
import asyncio
import random
import time

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest

registry = CollectorRegistry()
REQUESTS = Counter("http_requests_total", "Finished requests", ["method", "route", "status"], registry=registry)
SECONDS = Histogram("http_request_seconds", "Time until the answer", ["route"], registry=registry,
                    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5))
BUSY = Gauge("http_requests_in_progress", "Requests at this moment", registry=registry)

app = FastAPI(telemetry={"tracing": False, "metrics": False, "logs": False})


@app.middleware("http")
async def measure(request: Request, call_next):
    start = time.perf_counter()
    BUSY.inc()
    status = 500                                                    # stays 500 if the endpoint raises
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        BUSY.dec()
        route = request.scope.get("route")
        name = route.path if route else "not found"                 # /books/{book_id}, never /books/17
        REQUESTS.labels(request.method, name, status).inc()
        SECONDS.labels(name).observe(time.perf_counter() - start)


@app.get("/books/{book_id}")
async def book(book_id: int):
    if book_id > 40:
        raise HTTPException(404)
    await asyncio.sleep(0.015)
    return {"id": book_id}


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(registry), media_type="text/plain; version=0.0.4")


async def main():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        for i in range(1, 51):
            await client.get(f"/books/{i}")
        await client.get("/wp-login.php")
        text = (await client.get("/metrics")).text
    print("from /metrics after 51 requests:")
    for line in text.splitlines():
        if line.startswith("http_requests_total") or 'le="0.01"' in line or 'le="+Inf"' in line:
            print("  ", line)


asyncio.run(main())

# 10,000 requests, written into a histogram: most are quick, 1 in 50 hits a slow query
random.seed(7)
times = [random.uniform(0.015, 0.024) if random.random() > 0.02 else random.uniform(1.0, 2.4) for _ in range(10_000)]
for t in times:
    SECONDS.labels("/search").observe(t)


def quantile(q, route):
    """What Prometheus does in histogram_quantile: find the bucket, then a straight line inside it."""
    rows = [(float(s.labels["le"]), s.value) for m in registry.collect() for s in m.samples
            if s.name == "http_request_seconds_bucket" and s.labels["route"] == route]
    want, below, low = q * rows[-1][1], 0, 0.0
    for upper, count in rows:
        if count >= want:
            return low + (upper - low) * (want - below) / (count - below)
        below, low = count, upper


times.sort()
print(f"mean of /search: {sum(times) / len(times) * 1000:.0f} ms")
for q in (0.5, 0.95, 0.99):
    print(f"p{q * 100:.0f}: exact {times[int(q * len(times))] * 1000:5.0f} ms   from the buckets {quantile(q, '/search') * 1000:5.0f} ms")
buckets = 8 + 1 + 2                                                   # 8 limits, +Inf, _sum and _count
print(f"series with the route as label:  20 routes x {buckets} = {20 * buckets:,}")
print(f"series with the user id as well: 20 routes x 50,000 users x {buckets} = {20 * 50_000 * buckets:,}")
