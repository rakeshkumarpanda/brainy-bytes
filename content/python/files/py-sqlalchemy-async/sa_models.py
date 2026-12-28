# 1.2 SQLAlchemy 2.1 and Alembic: a real database behind the API
# Example "sa_models" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# SQLAlchemy 2.1 with asyncio on PostgreSQL: models, an engine, a session, the identity map and a unit of work.
# Needs a running PostgreSQL. pip install "sqlalchemy[asyncio]" asyncpg
import asyncio
import os
import textwrap

from sqlalchemy import ForeignKey, String, event, func, select
from sqlalchemy.ext.asyncio import AsyncAttrs, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")


class Base(AsyncAttrs, DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "author"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    books: Mapped[list["Book"]] = relationship(back_populates="author")


class Book(Base):
    __tablename__ = "book"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    year: Mapped[int | None]                                  # Optional in Python means NULL is allowed
    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"))
    author: Mapped[Author] = relationship(back_populates="books")


engine = create_async_engine(DATABASE_URL)
SQL = []
event.listen(engine.sync_engine, "before_cursor_execute",
             lambda conn, cursor, statement, *rest: SQL.append(textwrap.shorten(statement, 84, placeholder=" ...")))
Session = async_sessionmaker(engine, expire_on_commit=False)


async def main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)        # fine for a demo, Alembic does this in a project
    print("tables:", sorted(Base.metadata.tables))

    # 1. A unit of work: add objects, nothing is sent until flush or commit
    async with Session() as session:
        herbert = Author(name="Frank Herbert", books=[Book(title="Dune", year=1965), Book(title="Dune Messiah", year=1969)])
        session.add(herbert)
        SQL.clear()
        print("before commit, id is", herbert.id, "and SQL sent:", len(SQL))
        await session.commit()                               # INSERT author, INSERT books, COMMIT
        print("after commit, id is", herbert.id, "and SQL sent:")
        for s in SQL:
            print("   ", s)

    # 2. The identity map: one row is one Python object per session
    async with Session() as session:
        SQL.clear()
        a = await session.get(Author, herbert.id)
        b = await session.get(Author, herbert.id)              # found in the identity map, no SQL
        c = (await session.scalars(select(Author).where(Author.name == "Frank Herbert"))).one()
        print("same object:", a is b is c, "| SELECTs sent:", len(SQL), "(get() found the second one in the map, select() always asks)")

        # 3. Change tracking: edit attributes, the session writes only what changed
        a.name = "F. Herbert"
        print("dirty before flush:", [type(o).__name__ for o in session.dirty])
        SQL.clear()
        await session.flush()
        print("flush sent:", SQL[0])
        await session.rollback()                             # undo: nothing was committed
        print("after rollback the name is read again:", (await session.get(Author, herbert.id)).name)

    # 4. 2.0 style queries: select(), joins, aggregates
    async with Session() as session:
        stmt = (select(Author.name, func.count(Book.id).label("n"), func.min(Book.year))
                .join(Author.books).group_by(Author.name))
        print("per author:", (await session.execute(stmt)).all())
    await engine.dispose()


asyncio.run(main())
