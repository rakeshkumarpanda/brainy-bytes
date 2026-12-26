# 2.2 Observability for Python web services: logs, metrics, traces, load
# Example "obs_traces" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# One request across two services, seen as a trace. FastAPI makes its own spans since 0.142.0. The spans of httpx and
# SQLAlchemy come from small OpenTelemetry packages. Needs a running PostgreSQL.
# pip install "fastapi[standard]" httpx "sqlalchemy[asyncio]" asyncpg opentelemetry-sdk
#     opentelemetry-instrumentation-httpx opentelemetry-instrumentation-sqlalchemy
import asyncio
import os

import httpx
from fastapi import FastAPI, Header
from opentelemetry import trace
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")
engine = create_async_engine(DATABASE_URL)
spans = InMemorySpanExporter()                                          # in production: a BatchSpanProcessor with OTLP


def provider(name):
    p = TracerProvider(resource=Resource.create({"service.name": name}))
    p.add_span_processor(SimpleSpanProcessor(spans))
    return p


shop_provider, price_provider = provider("shop"), provider("prices")
seen = []

# ---------- the second service ----------
prices = FastAPI(telemetry={"tracer_provider": price_provider, "metrics": False, "logs": False, "operation_spans": False})


@prices.get("/prices/{book_id}")
async def price(book_id: int, traceparent: str = Header(default="none")):
    seen.append(traceparent)
    await asyncio.sleep(0.08)                                           # slow today
    return {"cents": 1200}


# ---------- the first service ----------
shop = FastAPI(telemetry={"tracer_provider": shop_provider, "metrics": False, "logs": False, "operation_spans": False})
tracer = trace.get_tracer("bookshop", tracer_provider=shop_provider)
SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine, tracer_provider=shop_provider)
price_client = httpx.AsyncClient(transport=httpx.ASGITransport(app=prices), base_url="http://prices")
HTTPXClientInstrumentor.instrument_client(price_client, tracer_provider=shop_provider)     # only this client


@shop.get("/authors/{author_id}")
async def author_page(author_id: int):
    async with engine.connect() as conn:
        ids = (await conn.execute(text("SELECT id FROM book WHERE author_id = :a"), {"a": author_id})).scalars().all()
        titles = [(await conn.execute(text("SELECT title FROM book WHERE id = :i"), {"i": i})).scalar_one() for i in ids]
    cost = (await price_client.get(f"/prices/{ids[0]}")).json()["cents"]
    with tracer.start_as_current_span("make the page") as span:          # a span of our own
        span.set_attribute("books", len(titles))
        await asyncio.sleep(0.01)
    return {"titles": titles, "cents": cost}


async def main():
    async with engine.begin() as conn:
        await conn.execute(text("CREATE TABLE book (id int PRIMARY KEY, title text, author_id int)"))
        await conn.execute(text("INSERT INTO book VALUES (1, 'Emma', 7), (2, 'Persuasion', 7), (3, 'Sanditon', 7)"))
    spans.clear()
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=shop), base_url="http://shop")
    await client.get("/authors/7")

    done = spans.get_finished_spans()
    children = {}
    for s in done:
        children.setdefault(s.parent.span_id if s.parent else None, []).append(s)

    def show(s, depth):
        ms = (s.end_time - s.start_time) / 1e6
        size = "slow" if ms > 50 else "quick"
        extra = s.attributes.get("db.statement") or s.attributes.get("db.query.text") or ""
        print(f"{'  ' * depth}{s.name}  [{s.resource.attributes['service.name']}] {size} {extra}")
        for child in sorted(children.get(s.context.span_id, []), key=lambda c: c.start_time):
            show(child, depth + 1)

    for root in children[None]:
        show(root, 0)
    trace_id = format(done[0].context.trace_id, "032x")
    print("all spans have the same trace id:", len({s.context.trace_id for s in done}) == 1)
    print("the prices service was given a traceparent header:", seen[0] != "none", " with that id:", trace_id in seen[0])
    print("parts of the header:", [len(part) for part in seen[0].split("-")], "characters for version, trace id, span id, flags")
    await engine.dispose()


asyncio.run(main())
