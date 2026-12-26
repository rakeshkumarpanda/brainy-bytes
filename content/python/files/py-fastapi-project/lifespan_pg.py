# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
# Example "lifespan_pg" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# A lifespan dependency: open the database engine once at start up, share it, check it, close it at shut down.
# Needs a running PostgreSQL. pip install "fastapi[standard]" "sqlalchemy[asyncio]" asyncpg httpx asgi-lifespan
import asyncio
import os
from collections.abc import AsyncIterator
from typing import Annotated

import httpx
from asgi_lifespan import LifespanManager
from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")


def create_app(url=DATABASE_URL) -> FastAPI:
    async def open_engine() -> AsyncIterator[AsyncEngine]:
        engine = create_async_engine(url, pool_size=5, max_overflow=0, pool_pre_ping=True)
        async with engine.connect() as conn:                   # fail fast: no database, no app
            version = (await conn.execute(text("SHOW server_version"))).scalar_one()
        print("start: engine ready, PostgreSQL", version.split(".")[0])
        yield engine                                           # the app serves requests while we wait here
        await engine.dispose()                                 # close every pooled connection
        print("stop:  engine disposed")

    Engine = Annotated[AsyncEngine, Depends(open_engine, scope="lifespan")]
    app = FastAPI()

    @app.get("/healthz/live")                                  # is the process up? never touches the database
    def live():
        return {"status": "ok"}

    @app.get("/healthz/ready")                                 # can it do real work? asks the database
    async def ready(engine: Engine):
        async with engine.connect() as conn:
            one = (await conn.execute(text("SELECT 1"))).scalar_one()
        return {"database": one == 1, "pool_size": engine.pool.size()}

    return app


async def main():
    app = create_app()
    async with LifespanManager(app) as manager:                # starts and stops the app, as uvicorn does
        transport = httpx.ASGITransport(app=manager.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            print("live: ", (await client.get("/healthz/live")).json())
            print("ready:", (await client.get("/healthz/ready")).json())
            many = await asyncio.gather(*[client.get("/healthz/ready") for _ in range(20)])
            print("20 ready checks at once:", {r.status_code for r in many}, "with a pool of 5")

    broken = create_app(DATABASE_URL.rsplit("/", 1)[0] + "/no_such_db")
    try:
        async with LifespanManager(broken):
            print("this line is never reached")
    except Exception as error:                                 # uvicorn stops here and never opens the port
        print("start up refused:", str(getattr(error, "orig", error)).splitlines()[0])


asyncio.run(main())
