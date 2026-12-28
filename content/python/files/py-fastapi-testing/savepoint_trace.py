# 1.3 Testing a FastAPI service on a real database
# Example "savepoint_trace" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# What the rollback per test really sends to PostgreSQL, step by step, including the app's own commit.
# Needs a running PostgreSQL. pip install "sqlalchemy[asyncio]" asyncpg
import asyncio
import os

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")
engine = create_async_engine(DATABASE_URL)
WATCH = [False]                                               # print SQL only for the test's own connection


def show(sql):
    if WATCH[0]:
        print("   sql:", sql)


sync = engine.sync_engine
for name in ("begin", "commit", "rollback"):                  # asyncpg sends these outside the cursor
    event.listen(sync, name, lambda *a, w=name.upper(): show(w))
event.listen(sync, "before_cursor_execute", lambda c, cur, sql, *a: show(" ".join(sql.split())[:60]))


async def count():
    WATCH[0], before = False, WATCH[0]
    async with engine.connect() as c:                         # a second, separate connection
        n = (await c.execute(text("SELECT count(*) FROM book"))).scalar_one()
    WATCH[0] = before
    return n


async def main():
    async with engine.begin() as c:
        await c.execute(text("CREATE TABLE book (id serial PRIMARY KEY, title text)"))
    WATCH[0] = True
    print("1. the fixture opens the test transaction")
    async with engine.connect() as conn:
        outer = await conn.begin()
        session = AsyncSession(bind=conn, join_transaction_mode="create_savepoint")
        print("2. the app adds a book and calls commit()")
        await session.execute(text("INSERT INTO book (title) VALUES ('Dune')"))
        await session.commit()
        print("3. inside the test the row is visible:", (await session.execute(text("SELECT count(*) FROM book"))).scalar_one())
        print("   another connection sees", await count(), "rows: nothing was really committed")
        print("4. the app fails half way and rolls back")
        await session.execute(text("INSERT INTO book (title) VALUES ('Emma')"))
        await session.rollback()
        print("   still visible in the test:", (await session.execute(text("SELECT count(*) FROM book"))).scalar_one(), "row")
        await session.close()
        print("5. the fixture rolls back the test transaction")
        await outer.rollback()
    WATCH[0] = False
    print("6. after the test the table holds", await count(), "rows")
    await engine.dispose()


asyncio.run(main())
