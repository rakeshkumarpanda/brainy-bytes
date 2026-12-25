# 1.2 SQLAlchemy 2.1 and Alembic: a real database behind the API
# Example "sa_late_commit" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Where the commit runs decides what the client is told. FastAPI runs the code after yield AFTER the answer by default.
# Needs a running PostgreSQL. pip install "fastapi[standard]" "sqlalchemy[asyncio]" asyncpg httpx
import asyncio
import os
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")
engine = create_async_engine(DATABASE_URL)
Sessions = async_sessionmaker(engine, expire_on_commit=False)


async def get_session():
    async with Sessions() as session:
        yield session
        print("      commit")
        await session.commit()


Late = Annotated[AsyncSession, Depends(get_session)]                    # scope="request" is the default
Early = Annotated[AsyncSession, Depends(get_session, scope="function")]  # commit before the answer is sent
app = FastAPI()


@app.exception_handler(IntegrityError)
async def on_conflict(request, exc):
    return JSONResponse({"title": "Unknown author"}, 409)


INSERT = text("INSERT INTO book (title, author_id) VALUES ('Dune', 999)")   # there is no author 999


@app.post("/late", status_code=201)
async def late(db: Late):
    await db.execute(INSERT)                                   # accepted for now, the check waits for COMMIT
    return {"saved": True}


@app.post("/early", status_code=201)
async def early(db: Early):
    await db.execute(INSERT)
    return {"saved": True}


async def main():
    async with engine.begin() as c:
        await c.execute(text("CREATE TABLE author (id int PRIMARY KEY)"))
        await c.execute(text("CREATE TABLE book (id serial PRIMARY KEY, title text, author_id int "
                             "REFERENCES author DEFERRABLE INITIALLY DEFERRED)"))

    async def logged(scope, receive, send):                    # prints the moment the answer leaves
        async def spy(message):
            if message["type"] == "http.response.start":
                print("      answer sent, status", message["status"])
            await send(message)
        await app(scope, receive, spy)

    transport = httpx.ASGITransport(app=logged, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for path in ("/late", "/early"):
            print("POST", path)
            r = await client.post(path)
            print("   the client reads", r.status_code, r.json())
    async with engine.connect() as c:
        print("books in the table:", (await c.execute(text("SELECT count(*) FROM book"))).scalar_one())
    await engine.dispose()


asyncio.run(main())
