# 1.3 Testing a FastAPI service on a real database
# Example "test_first" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# First tests of an async FastAPI app: a client without a network, the lifespan, and the event loop settings.
# The program writes the files and runs the real pytest twice.
# pip install "fastapi[standard]" httpx pytest pytest-asyncio asgi-lifespan
import os
import subprocess
import sys
import tempfile

APP = '''
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request


@asynccontextmanager
async def lifespan(app):
    app.state.prices = {"Dune": 12}                    # stands for a pool that is opened at the start
    app.state.gate = asyncio.Lock()
    yield
    app.state.prices.clear()


app = FastAPI(lifespan=lifespan)


@app.get("/price/{title}")
async def price(title: str, request: Request):
    async with request.app.state.gate:
        if title not in request.app.state.prices:
            raise HTTPException(404, "No such book")
        return {"title": title, "price": request.app.state.prices[title]}


@app.get("/broken")
async def broken():
    return 1 / 0
'''
NO_START = '''
import httpx
from app import app


async def test_price_without_lifespan():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/price/Dune")).status_code == 200
'''
CONFTEST = '''
import httpx
import pytest
from asgi_lifespan import LifespanManager
from app import app


@pytest.fixture(scope="session")
async def running_app():
    async with LifespanManager(app) as manager:        # runs the code before yield, and after the tests the rest
        yield manager.app


@pytest.fixture
async def client(running_app):
    transport = httpx.ASGITransport(app=running_app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
'''
TESTS = '''
async def test_known_book(client):
    r = await client.get("/price/Dune")
    assert r.status_code == 200
    assert r.json() == {"title": "Dune", "price": 12}


async def test_unknown_book_is_404(client):
    r = await client.get("/price/Emma")
    assert r.status_code == 404


async def test_a_bug_becomes_a_500(client):
    assert (await client.get("/broken")).status_code == 500


async def test_wrong_on_purpose(client):
    r = await client.get("/price/Dune")
    assert r.json() == {"title": "Dune", "price": 15}
'''
INI = """[pytest]
asyncio_mode = auto
asyncio_default_fixture_loop_scope = session
asyncio_default_test_loop_scope = session
"""


def pytest_run(files):
    folder = tempfile.mkdtemp()
    for name, body in {"app.py": APP, "pytest.ini": INI, **files}.items():
        with open(os.path.join(folder, name), "w") as f:
            f.write(body)
    r = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", "--tb=short"], cwd=folder,
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if ("::" in line and "[" in line) or (line.startswith("E  ") and "Error" in line) or " passed" in line or " failed" in line:
            print("  ", line.split(" [")[0].split(" in 0.")[0].strip("= "))


print("1. a client on the app, nobody ran the lifespan")
pytest_run({"test_a.py": NO_START})
print("2. the lifespan runs once for all tests")
pytest_run({"conftest.py": CONFTEST, "test_b.py": TESTS})
