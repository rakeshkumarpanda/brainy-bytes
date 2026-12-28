# 1.2 SQLAlchemy 2.1 and Alembic: a real database behind the API
# Example "sa_race" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Ten customers buy the last books at the same moment: a lost update, and three ways to prevent it.
# Needs a running PostgreSQL. pip install "sqlalchemy[asyncio]" asyncpg
import asyncio
import os

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.orm.exc import StaleDataError

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")


class Base(DeclarativeBase):
    pass


class Book(Base):
    __tablename__ = "book"
    id: Mapped[int] = mapped_column(primary_key=True)
    stock: Mapped[int]


class Game(Base):                                              # the same, with a version number
    __tablename__ = "game"
    id: Mapped[int] = mapped_column(primary_key=True)
    stock: Mapped[int]
    version: Mapped[int] = mapped_column()
    __mapper_args__ = {"version_id_col": version}


engine = create_async_engine(DATABASE_URL, pool_size=10)
Session = async_sessionmaker(engine, expire_on_commit=False)


async def naive(s):
    book = await s.get(Book, 1)                                # 1. read
    if book.stock < 1:
        return "sold out"
    await asyncio.sleep(0.02)                                  # 2. think: prices, vouchers, anything
    book.stock -= 1                                            # 3. write what we worked out from the old value
    await s.commit()
    return "sold"


async def locked(s):
    book = await s.get(Book, 1, with_for_update=True)          # SELECT ... FOR UPDATE: the others wait here
    if book.stock < 1:
        return "sold out"
    await asyncio.sleep(0.02)
    book.stock -= 1
    await s.commit()
    return "sold"


async def one_statement(s):
    left = await s.scalar(update(Book).where(Book.id == 1, Book.stock >= 1)
                          .values(stock=Book.stock - 1).returning(Book.stock))
    await s.commit()
    return "sold out" if left is None else "sold"


async def versioned(s):
    for attempt in range(1, 21):
        game = await s.get(Game, 1, populate_existing=True)
        if game.stock < 1:
            return "sold out"
        await asyncio.sleep(0.02)
        game.stock -= 1
        try:
            await s.commit()                                   # UPDATE ... WHERE id = 1 AND version = <the one we read>
            RETRIES.append(attempt - 1)
            return "sold"
        except StaleDataError:
            await s.rollback()                                 # somebody was faster: read again
    return "gave up"

RETRIES = []


async def buy(how):
    async with Session() as s:
        return await how(s)


async def main():
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.create_all)
    print("stock 6, and 10 customers want one book each")
    for how, table in [(naive, Book), (locked, Book), (one_statement, Book), (versioned, Game)]:
        async with Session() as s:
            await s.merge(table(id=1, stock=6) if table is Book else Game(id=1, stock=6, version=1))
            await s.commit()
        got = await asyncio.gather(*[buy(how) for _ in range(10)])
        async with Session() as s:
            left = await s.scalar(select(table.stock).where(table.id == 1))
        sold = got.count("sold")
        print(f"{how.__name__:14} sold {sold:2}  sold out {got.count('sold out')}  stock now {left:2}"
              f"   {'OK' if sold + left == 6 else 'WRONG: 6 books became ' + str(sold + left)}")
    print("the versioned way had to try again", "some times" if sum(RETRIES) else "never")
    await engine.dispose()


asyncio.run(main())
