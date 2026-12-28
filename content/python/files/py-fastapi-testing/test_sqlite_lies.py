# 1.3 Testing a FastAPI service on a real database
# Example "test_sqlite_lies" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# The same five checks on two databases. SQLite says yes to things that PostgreSQL refuses, so tests on SQLite
# pass while production fails. Needs a running PostgreSQL. pip install "sqlalchemy[asyncio]" asyncpg aiosqlite
import asyncio
import os

from sqlalchemy import ForeignKey, String, func, insert, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "author"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(10))


class Book(Base):
    __tablename__ = "book"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    stock: Mapped[int] = mapped_column(default=0)
    author_id: Mapped[int | None] = mapped_column(ForeignKey("author.id"))


async def attempt(engine, work):
    try:
        async with engine.begin() as conn:
            return await work(conn)
    except DBAPIError as error:                               # SQLAlchemy wraps the error of the driver
        return "refused: " + type(error.orig.__cause__ or error.orig).__name__


async def long_name(conn):
    await conn.execute(insert(Author).values(name="Ursula K. Le Guin"))
    return "stored"


async def missing_author(conn):
    await conn.execute(insert(Book).values(title="Ghost", author_id=999))
    return "stored"


async def text_as_number(conn):
    await conn.execute(text("INSERT INTO book (title, stock) VALUES ('Dune', 'many')"))
    return "stored"


async def search(conn):
    await conn.execute(insert(Author).values(name="Herbert"))
    n = await conn.scalar(select(func.count()).select_from(Author).where(Author.name.like("herb%")))
    return f"{n} found"


async def lock(conn):
    query = select(Book).with_for_update()
    return "lock sent" if "FOR UPDATE" in str(query.compile(conn.engine)) else "no lock, no warning"


async def main():
    results = {}
    for name, url in (("SQLite", "sqlite+aiosqlite:///:memory:"), ("PostgreSQL", DATABASE_URL)):
        engine = create_async_engine(url)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        for check in (long_name, missing_author, text_as_number, search, lock):
            results.setdefault(check.__name__, []).append(await attempt(engine, check))
        await engine.dispose()
    print(f"{'check':<16}{'SQLite':<22}PostgreSQL")
    for check, (lite, pg) in results.items():
        print(f"{check:<16}{lite:<22}{pg}")


asyncio.run(main())
