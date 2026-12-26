# 1.2 SQLAlchemy 2.1 and Alembic: a real database behind the API
# Example "sa_nplus1" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Lazy loads and the N + 1 problem with async SQLAlchemy, and the loader options that fix it.
# Needs a running PostgreSQL. pip install "sqlalchemy[asyncio]" asyncpg
import asyncio
import os
import time

from sqlalchemy import ForeignKey, event, select
from sqlalchemy.exc import InvalidRequestError, MissingGreenlet
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, joinedload, mapped_column, raiseload, relationship, selectinload

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")


class Base(AsyncAttrs, DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "author"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    books: Mapped[list["Book"]] = relationship(back_populates="author")       # lazy="select" is the default


class Book(Base):
    __tablename__ = "book"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"), index=True)
    author: Mapped[Author] = relationship(back_populates="books")


engine = create_async_engine(DATABASE_URL)
SENT = []                                                     # every SQL statement the engine sends
event.listen(engine.sync_engine, "before_cursor_execute", lambda conn, cur, sql, *rest: SENT.append(" ".join(sql.split())))
Session = async_sessionmaker(engine, expire_on_commit=False)


async def seed(n_authors=20, per_author=3):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with Session() as s:
        s.add_all([Author(name=f"Author {i}", books=[Book(title=f"Book {i}.{j}") for j in range(per_author)])
                   for i in range(n_authors)])
        await s.commit()


async def run(label, options=(), awaitable=False):
    async with Session() as s:
        SENT.clear()
        start = time.perf_counter()
        authors = (await s.scalars(select(Author).options(*options).order_by(Author.id))).unique().all()
        try:
            total = 0
            for a in authors:
                books = await a.awaitable_attrs.books if awaitable else a.books
                total += len(books)
            ms = (time.perf_counter() - start) * 1000
            print(f"{label:36} {len(authors)} authors, {total} books, {len(SENT):2} SQL statements, {ms:5.1f} ms")
            if label.startswith(("3", "4")):
                for sql in SENT:
                    print("      sent:", sql[:84] + ("..." if len(sql) > 84 else ""))
        except (MissingGreenlet, InvalidRequestError) as error:
            print(f"{label:36} {type(error).__name__}: {str(error).split('(')[0][:58]}")


async def main():
    await seed()
    await run("1. plain a.books (lazy load)")
    await run("2. await a.awaitable_attrs.books", awaitable=True)
    await run("3. selectinload(Author.books)", [selectinload(Author.books)])
    await run("4. joinedload(Author.books)", [joinedload(Author.books)])
    await run("5. raiseload('*'), then a.books", [raiseload("*")])

    await engine.dispose()


asyncio.run(main())
