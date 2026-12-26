# 2.1 Streaming, Server-Sent Events and WebSockets in FastAPI
# Example "files_stream" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Big files without big memory: an upload and a CSV download, each written once in the hungry way and once in pieces.
# Needs a running PostgreSQL, and Linux or WSL for the memory number. pip install "fastapi[standard]" "sqlalchemy[asyncio]" asyncpg httpx
import os
import signal
import subprocess
import sys
import tempfile
import time

import httpx

PORT = int(os.environ.get("APP_PORT", "8000"))
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")
MAIN = '''
import csv
import io
import os
import tempfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import PlainTextResponse, StreamingResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(os.environ["DATABASE_URL"])
LIMIT = 80 * 1024 * 1024
QUERY = text("SELECT n AS id, 'customer ' || n AS name, n % 90 AS amount FROM generate_series(1, 300000) AS n")


@asynccontextmanager
async def lifespan(app):
    async with engine.connect() as conn:                        # one row, so that everything is loaded before we measure
        await conn.execute(text("SELECT 1"))
    yield
    await engine.dispose()

app = FastAPI(lifespan=lifespan)


@app.get("/peak")
def peak():
    with open("/proc/self/status") as f:                        # Linux keeps the highest memory of a process here, in KB
        return next(int(line.split()[1]) for line in f if line.startswith("VmHWM")) // 1024


@app.post("/upload/whole")
async def upload_whole(file: UploadFile):
    data = await file.read()                                    # all of it in memory at once
    with tempfile.TemporaryFile() as out:
        out.write(data)
    return {"bytes": len(data)}


@app.put("/upload/pieces")
async def upload_pieces(request: Request):
    size = 0
    with tempfile.TemporaryFile() as out:
        async for piece in request.stream():                    # as the bytes arrive from the network
            size += len(piece)
            if size > LIMIT:
                raise HTTPException(413, "At most 80 MB")
            out.write(piece)
    return {"bytes": size}


def as_csv(rows):
    buffer = io.StringIO()
    csv.writer(buffer).writerows(rows)
    return buffer.getvalue()


@app.get("/orders/whole.csv", response_class=PlainTextResponse)
async def whole():
    async with engine.connect() as conn:
        rows = (await conn.execute(QUERY)).all()
    return as_csv(rows)


@app.get("/orders/pieces.csv", response_class=StreamingResponse)
async def pieces() -> AsyncIterator[str]:
    async with engine.connect() as conn:
        result = await conn.stream(QUERY, execution_options={"yield_per": 1000})
        async for rows in result.partitions(1000):              # 1,000 rows at a time, through a cursor in the database
            yield as_csv(rows)
'''
folder = tempfile.mkdtemp()
with open(os.path.join(folder, "main.py"), "w") as f:
    f.write(MAIN)
MB = 1024 * 1024


def body(size):
    for _ in range(size // MB):
        yield b"x" * MB


def case(label, call):
    """A new server for each case, because the highest memory of a process never goes down again."""
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(PORT), "--no-access-log"], cwd=folder,
                              env={**os.environ, "DATABASE_URL": DATABASE_URL}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    client = httpx.Client(base_url=f"http://127.0.0.1:{PORT}", timeout=60)
    for _ in range(100):
        try:
            before = client.get("/peak").json()
            break
        except httpx.ConnectError:
            time.sleep(0.1)
    what = call(client)
    grew = client.get("/peak").json() - before
    print(f"{label:28} {what:32} memory grew by {'less than 20' if grew < 20 else 'more than ' + str(grew // 25 * 25)} MB")
    server.send_signal(signal.SIGTERM)
    server.wait(timeout=10)


def download(path):
    def call(client):
        lines = 0
        with client.stream("GET", path) as r:
            for piece in r.iter_bytes():
                lines += piece.count(b"\n")
        return f"{r.status_code}, {lines:,} lines"
    return call


case("upload 60 MB, whole", lambda c: str(c.post("/upload/whole", files={"file": b"x" * 60 * MB}).status_code) + ", 60 MB stored")
case("upload 60 MB, in pieces", lambda c: str(c.put("/upload/pieces", content=body(60 * MB)).status_code) + ", 60 MB stored")
case("upload 100 MB, in pieces", lambda c: (lambda r: f"{r.status_code}, {r.json()['detail']}")(c.put("/upload/pieces", content=body(100 * MB))))
case("CSV of 300,000 rows, whole", download("/orders/whole.csv"))
case("CSV of 300,000 rows, pieces", download("/orders/pieces.csv"))
