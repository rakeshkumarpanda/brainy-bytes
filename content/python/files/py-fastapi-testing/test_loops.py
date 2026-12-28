# 1.3 Testing a FastAPI service on a real database
# Example "test_loops" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# One engine, two tests, two event loops: the error that everybody meets once, and the setting that ends it.
# Needs a running PostgreSQL. pip install pytest pytest-asyncio "sqlalchemy[asyncio]" asyncpg
import os
import subprocess
import sys
import tempfile

TESTS = '''
import asyncio
import os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop"))
loops = set()


async def ask():
    loops.add(id(asyncio.get_running_loop()))
    async with engine.connect() as conn:               # the connection goes back to the pool and is used again
        return await conn.scalar(text("SELECT 1"))


async def test_one():
    assert await ask() == 1


async def test_two():
    assert await ask() == 1


def test_count_loops():
    print("event loops used:", len(loops))
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "test_loops.py"), "w") as f:
    f.write(TESTS)
for title, extra in (("asyncio_mode = auto and nothing else", ""),
                     ("with both loop scopes set to session", "asyncio_default_fixture_loop_scope = session\n"
                      "asyncio_default_test_loop_scope = session\n")):
    with open(os.path.join(folder, "pytest.ini"), "w") as f:
        f.write("[pytest]\nasyncio_mode = auto\n" + extra)
    r = subprocess.run([sys.executable, "-m", "pytest", "-v", "-s", "-p", "no:cacheprovider", "--tb=line"], cwd=folder,
                       capture_output=True, text=True)
    print(title)
    errors = set()
    for line in r.stdout.splitlines():
        if not line.startswith("FAILED") and "::" in line and ("PASSED" in line or "FAILED" in line):
            print("  ", line.split("::")[1].split(" [")[0].split(" in ")[0])
        elif "event loops used" in line:
            print("  ", line.split("test_count_loops ")[-1])
        for word in ("attached to a different loop", "another operation is in progress", "Event loop is closed"):
            if word in line and word not in errors:
                errors.add(word)
                print("   error text:", word)
