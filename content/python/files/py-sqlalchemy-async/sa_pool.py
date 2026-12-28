# 1.2 SQLAlchemy 2.1 and Alembic: a real database behind the API
# Example "sa_pool" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# The connection pool under load: pool_size, max_overflow, pool_timeout, and what PostgreSQL sees.
# Needs a running PostgreSQL. pip install "sqlalchemy[asyncio]" asyncpg
import asyncio
import os
import time

from sqlalchemy import text
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")


async def request(engine, i, results):
    start = time.perf_counter()
    try:
        async with engine.connect() as conn:                  # borrow a connection from the pool
            await conn.execute(text("SELECT pg_sleep(0.3)"))  # a slow query: 0.3 s
        results.append((i, "ok", time.perf_counter() - start))
    except PoolTimeout:
        results.append((i, "pool timeout", time.perf_counter() - start))


async def load(pool_size, max_overflow, timeout, n=8):
    engine = create_async_engine(DATABASE_URL, pool_size=pool_size, max_overflow=max_overflow, pool_timeout=timeout)
    results = []
    start = time.perf_counter()
    await asyncio.gather(*[request(engine, i, results) for i in range(n)])
    total = time.perf_counter() - start
    ok = [r for r in results if r[1] == "ok"]
    waits = sorted(round(r[2], 1) for r in ok)
    print(f"pool_size={pool_size} max_overflow={max_overflow} timeout={timeout}s: {len(ok)} of {n} ok, "
          f"{n - len(ok)} timed out, total {total:.1f} s, finish times {waits}")
    await engine.dispose()


async def server_side_view():
    engine = create_async_engine(DATABASE_URL, pool_size=3, max_overflow=0)
    async with engine.connect() as a, engine.connect() as b:
        await a.execute(text("SELECT 1"))
        await b.execute(text("SELECT 1"))
        async with engine.connect() as watcher:
            q = text("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() AND backend_type = 'client backend'")
            print("PostgreSQL sees", (await watcher.execute(q)).scalar_one(), "connections from this program |",
                  engine.pool.status())
    print("after the blocks:", engine.pool.status())
    async with engine.connect() as conn:
        print("max_connections on this server:", (await conn.execute(text("SHOW max_connections"))).scalar_one())
    await engine.dispose()


async def one_session_many_tasks():
    engine = create_async_engine(DATABASE_URL)
    async with AsyncSession(engine) as session:
        # WRONG: one session shared by two tasks at the same time
        got = await asyncio.gather(session.execute(text("SELECT pg_sleep(0.1)")), session.execute(text("SELECT 1")),
                                   return_exceptions=True)
        errors = [g for g in got if isinstance(g, InvalidRequestError)]
        print("one session in two tasks:", str(errors[0]).split(";")[0][:70] if errors else "no error this time")
    async def own(i):                                         # RIGHT: each task opens its own session
        async with AsyncSession(engine) as s:
            return (await s.execute(text(f"SELECT {i}"))).scalar_one()
    print("one session per task:", await asyncio.gather(*[own(i) for i in range(3)]))
    await engine.dispose()


async def main():
    await load(pool_size=8, max_overflow=0, timeout=5)        # enough connections: all run together
    await load(pool_size=2, max_overflow=2, timeout=5)        # 4 at a time: two waves
    await load(pool_size=2, max_overflow=0, timeout=0.5)      # too few and a short timeout: some fail
    await server_side_view()
    await one_session_many_tasks()


asyncio.run(main())
