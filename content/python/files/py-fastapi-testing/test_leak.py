# 1.3 Testing a FastAPI service on a real database
# Example "test_leak" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# What goes wrong without a rollback per test: the same tests share one real database and leak into each other.
# Needs a running PostgreSQL. pip install pytest pytest-asyncio "sqlalchemy[asyncio]" asyncpg
import os
import subprocess
import sys
import tempfile

CONFTEST = '''
import os
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

engine = create_async_engine(os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop"))
ROLLBACK = os.environ["ROLLBACK"] == "1"


@pytest.fixture(scope="session", autouse=True)
async def schema():
    async with engine.begin() as c:
        await c.execute(text("DROP TABLE IF EXISTS book"))
        await c.execute(text("CREATE TABLE book (id serial PRIMARY KEY, title text UNIQUE)"))
    yield
    await engine.dispose()


@pytest.fixture
async def db():
    async with engine.connect() as conn:
        outer = await conn.begin()
        s = AsyncSession(bind=conn, join_transaction_mode="create_savepoint")
        yield s
        await s.close()
        if ROLLBACK:
            await outer.rollback()                     # the fix
        else:
            await outer.commit()                       # what a naive fixture does: keep the data
'''
TESTS = '''
from sqlalchemy import text


async def add(db, title):
    await db.execute(text("INSERT INTO book (title) VALUES (:t)"), {"t": title})
    await db.commit()


async def count(db):
    return (await db.execute(text("SELECT count(*) FROM book"))).scalar_one()


async def test_add_one_book(db):
    await add(db, "Dune")
    assert await count(db) == 1


async def test_add_two_books(db):
    await add(db, "Dune")
    await add(db, "Emma")
    assert await count(db) == 2


async def test_list_is_empty_at_start(db):
    assert await count(db) == 0
'''
INI = "[pytest]\nasyncio_mode = auto\nasyncio_default_fixture_loop_scope = session\nasyncio_default_test_loop_scope = session\n"

folder = tempfile.mkdtemp()
for name, body in [("conftest.py", CONFTEST), ("test_books.py", TESTS), ("pytest.ini", INI)]:
    with open(os.path.join(folder, name), "w") as f:
        f.write(body)

for rollback in ("0", "1"):
    print("WITH a rollback per test:" if rollback == "1" else "WITHOUT a rollback per test:")
    env = dict(os.environ, ROLLBACK=rollback)
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no", "-rf"], cwd=folder,
                       capture_output=True, text=True, env=env)
    for line in r.stdout.splitlines():
        if line.startswith("FAILED") or " passed" in line or " failed" in line:
            print("  ", line.replace("sqlalchemy.exc.", "")[:100])
