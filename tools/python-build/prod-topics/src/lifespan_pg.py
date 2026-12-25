# Lifespan: open the database engine once at start up, share it, check it, close it at shut down.
# Needs a running PostgreSQL. pip install "fastapi[standard]" "sqlalchemy[asyncio]" asyncpg httpx
import asyncio
import os
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")
LOG = []


def make_lifespan(url):
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = create_async_engine(url, pool_size=5, max_overflow=0, pool_pre_ping=True)
        async with engine.connect() as conn:               # fail fast: no database, no app
            version = (await conn.execute(text("SHOW server_version"))).scalar_one()
        LOG.append(f"start: engine ready, PostgreSQL {version.split()[0].split('.')[0]}")
        app.state.engine = engine
        yield                                              # the app serves requests while we wait here
        await engine.dispose()                             # close every pooled connection
        LOG.append("stop: engine disposed")
    return lifespan


def get_engine(request: Request) -> AsyncEngine:
    return request.app.state.engine


Engine = Annotated[AsyncEngine, Depends(get_engine)]


def create_app(url=DATABASE_URL) -> FastAPI:
    app = FastAPI(lifespan=make_lifespan(url))

    @app.get("/healthz/live")                              # is the process up? never touches the database
    def live():
        return {"status": "ok"}

    @app.get("/healthz/ready")                             # can it do real work? asks the database
    async def ready(engine: Engine):
        async with engine.connect() as conn:
            one = (await conn.execute(text("SELECT 1"))).scalar_one()
        pool = engine.pool
        return {"database": one == 1, "pool_size": pool.size(), "checked_in": pool.checkedin()}

    return app


async def main():
    app = create_app()
    async with app.router.lifespan_context(app):            # what uvicorn does when the server starts
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            print("live: ", (await client.get("/healthz/live")).json())
            print("ready:", (await client.get("/healthz/ready")).json())
            many = await asyncio.gather(*[client.get("/healthz/ready") for _ in range(20)])
            print("20 ready checks at once:", sorted({r.status_code for r in many}), "with a pool of 5")
    print("\n".join(LOG))

    broken = create_app(DATABASE_URL.rsplit("/", 1)[0] + "/no_such_db")
    try:
        async with broken.router.lifespan_context(broken):
            pass
    except Exception as error:                             # uvicorn stops here and never opens the port
        print("start up refused:", str(getattr(error, "orig", error)).splitlines()[0][:70])


asyncio.run(main())
