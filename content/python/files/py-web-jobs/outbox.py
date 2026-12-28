# 1.4 Background jobs: BackgroundTasks, Celery and Django Tasks
# Example "outbox" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Save an order and tell a worker about it: three ways, and a crash or a failure at the worst moment.
# Needs a running PostgreSQL and Redis. pip install "sqlalchemy[asyncio]" asyncpg redis
import asyncio
import json
import os

import redis.asyncio as redis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")
engine = create_async_engine(DATABASE_URL)
r = redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"), decode_responses=True)


class Crash(Exception):
    """The process is killed at this point."""


async def queue_first(book, crash=False, wrong=False):
    async with engine.begin() as c:
        order = await c.scalar(text("INSERT INTO orders (book) VALUES (:b) RETURNING id"), {"b": book})
        await r.lpush("jobs", json.dumps({"receipt_for": order}))          # the worker may start right now
        await look_as_worker("before the commit")
        if wrong:
            raise ValueError("payment refused")                            # rolls the order back


async def commit_first(book, crash=False, wrong=False):
    async with engine.begin() as c:
        order = await c.scalar(text("INSERT INTO orders (book) VALUES (:b) RETURNING id"), {"b": book})
        if wrong:
            raise ValueError("payment refused")
    if crash:
        raise Crash                                                        # the order is saved, the job is not sent
    await r.lpush("jobs", json.dumps({"receipt_for": order}))


async def outbox(book, crash=False, wrong=False):
    async with engine.begin() as c:
        order = await c.scalar(text("INSERT INTO orders (book) VALUES (:b) RETURNING id"), {"b": book})
        await c.execute(text("INSERT INTO outbox (payload) VALUES (:p)"), {"p": json.dumps({"receipt_for": order})})
        if wrong:
            raise ValueError("payment refused")
    if crash:
        raise Crash


async def relay():
    """Runs all the time in a process of its own: move rows from the outbox to the queue."""
    async with engine.begin() as c:
        rows = (await c.execute(text("SELECT id, payload FROM outbox ORDER BY id LIMIT 100 FOR UPDATE SKIP LOCKED"))).all()
        for row in rows:
            await r.lpush("jobs", row.payload)
            await c.execute(text("DELETE FROM outbox WHERE id = :i"), {"i": row.id})
    return len(rows)


async def look_as_worker(when):
    job = json.loads(await r.lindex("jobs", 0))
    async with engine.connect() as c:
        found = await c.scalar(text("SELECT count(*) FROM orders WHERE id = :i"), {"i": job["receipt_for"]})
    print(f"      a quick worker looks for the order {when}: {'found' if found else 'NOT FOUND'}")


async def show(way, **how):
    async with engine.begin() as c:
        await c.execute(text("TRUNCATE orders, outbox RESTART IDENTITY"))
    await r.delete("jobs")
    try:
        await way("Dune", **how)
        end = "ok"
    except (Crash, ValueError) as e:
        end = "crash after the commit" if isinstance(e, Crash) else "error, rolled back"
    moved = await relay()
    async with engine.connect() as c:
        orders = await c.scalar(text("SELECT count(*) FROM orders"))
    jobs = await r.llen("jobs")
    note = "OK" if orders == jobs else "order without a job" if orders else "job without an order"
    print(f"   {end:<24} orders {orders}  jobs {jobs}  {note}" + (f"  (relay moved {moved})" if moved else ""))


async def main():
    async with engine.begin() as c:
        await c.execute(text("CREATE TABLE orders (id bigserial PRIMARY KEY, book text)"))
        await c.execute(text("CREATE TABLE outbox (id bigserial PRIMARY KEY, payload text)"))
    print("1. queue first, commit later")
    await show(queue_first)
    await show(queue_first, wrong=True)
    print("2. commit first, queue later")
    await show(commit_first)
    await show(commit_first, wrong=True)
    await show(commit_first, crash=True)
    print("3. outbox: the job is a row in the same transaction")
    await show(outbox)
    await show(outbox, wrong=True)
    await show(outbox, crash=True)
    await r.aclose()
    await engine.dispose()


asyncio.run(main())
