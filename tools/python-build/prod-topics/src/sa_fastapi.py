# SQLAlchemy in a FastAPI project: one AsyncSession per request, a repository, commit or roll back,
# and database errors turned into clean API answers. Needs a running PostgreSQL.
# pip install "fastapi[standard]" "sqlalchemy[asyncio]" asyncpg httpx
import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy import CheckConstraint, String, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")


# ---------- app/db/models.py ----------
class Base(DeclarativeBase):
    pass


class Book(Base):
    __tablename__ = "book"
    __table_args__ = (CheckConstraint("stock >= 0", name="stock_not_negative"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    isbn: Mapped[str] = mapped_column(String(13), unique=True)
    title: Mapped[str]
    stock: Mapped[int] = mapped_column(default=0)


# ---------- app/schemas.py: Pydantic reads ORM objects with from_attributes ----------
class BookIn(BaseModel):
    isbn: str
    title: str
    stock: int = 0


class BookOut(BookIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------- app/db/session.py ----------
@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = create_async_engine(DATABASE_URL, pool_size=5, pool_pre_ping=True)
    async with engine.begin() as conn:                          # a project runs Alembic instead
        await conn.run_sync(Base.metadata.create_all)
    app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
    yield
    await engine.dispose()


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.sessions() as session:
        try:
            yield session                                       # the endpoint runs here
            await session.commit()                              # one commit per request, after the work
        except Exception:
            await session.rollback()                            # any error: nothing is half saved
            raise


DB = Annotated[AsyncSession, Depends(get_session)]


# ---------- app/repositories/books.py: the only place that writes SQL for books ----------
class BookRepo:
    def __init__(self, session: DB):
        self.s = session

    async def get(self, book_id: int) -> Book | None:
        return await self.s.get(Book, book_id)

    async def add(self, data: BookIn) -> Book:
        book = Book(**data.model_dump())
        self.s.add(book)
        try:
            await self.s.flush()                                # send the INSERT now to learn the id and errors
        except IntegrityError as error:
            raise HTTPException(409, f"conflict: {error.orig.__class__.__name__}") from None
        return book


Repo = Annotated[BookRepo, Depends()]
app = FastAPI(lifespan=lifespan)


@app.post("/books", response_model=BookOut, status_code=201)
async def add_book(data: BookIn, repo: Repo):
    return await repo.add(data)


@app.post("/books/{book_id}/sell", response_model=BookOut)
async def sell(book_id: int, qty: int, repo: Repo):
    book = await repo.get(book_id)
    if book is None:
        raise HTTPException(404, "Book not found")
    book.stock -= qty                                           # the CHECK constraint guards the floor
    try:
        await repo.s.flush()
    except IntegrityError:
        raise HTTPException(409, "not enough stock") from None
    return book


async def main():
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
            for label, url, kw in [
                ("add Dune", "/books", {"json": {"isbn": "9780441013593", "title": "Dune", "stock": 3}}),
                ("same isbn again", "/books", {"json": {"isbn": "9780441013593", "title": "Copy"}}),
                ("sell 2", "/books/1/sell?qty=2", {}),
                ("sell 5 (only 1 left)", "/books/1/sell?qty=5", {}),
                ("sell a missing book", "/books/9/sell?qty=1", {}),
            ]:
                r = await c.post(url, **kw)
                print(f"{label:22} {r.status_code} {r.json()}")
        async with app.state.sessions() as s:                  # what is really in the table now
            print("in the database:", [(b.id, b.title, b.stock) for b in await s.scalars(select(Book))])


asyncio.run(main())
