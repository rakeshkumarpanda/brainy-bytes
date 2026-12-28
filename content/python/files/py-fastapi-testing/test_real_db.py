# 1.3 Testing a FastAPI service on a real database
# Example "test_real_db" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# A real test suite for a FastAPI app on a real PostgreSQL: one transaction per test that is always rolled back,
# dependency overrides, httpx.AsyncClient and factories. The program writes the files and runs the real pytest.
# Needs a running PostgreSQL. pip install pytest pytest-asyncio httpx "fastapi[standard]" "sqlalchemy[asyncio]" asyncpg
import os
import subprocess
import sys
import tempfile

FILES = {}
FILES["app.py"] = '''
import os
from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import ForeignKey, String, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "author"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class Book(Base):
    __tablename__ = "book"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    stock: Mapped[int] = mapped_column(default=0)
    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"))


engine = create_async_engine(DATABASE_URL)
Sessions = async_sessionmaker(engine, expire_on_commit=False)


async def get_session():
    async with Sessions() as session:
        yield session


class Mailer:                                          # talks to a real email service in production
    def send(self, to: str, text: str):
        raise RuntimeError("no network in tests")


def get_mailer():
    return Mailer()


DB = Annotated[AsyncSession, Depends(get_session)]
app = FastAPI()


class Sale(BaseModel):
    qty: int
    email: str


@app.post("/books/{book_id}/sell")
async def sell(book_id: int, sale: Sale, db: DB, mailer: Annotated[Mailer, Depends(get_mailer)]):
    book = await db.get(Book, book_id, with_for_update=True)
    if book is None:
        raise HTTPException(404, "Book not found")
    if book.stock < sale.qty:
        raise HTTPException(409, "Not enough stock")
    book.stock -= sale.qty
    await db.commit()                                  # the app really commits
    mailer.send(sale.email, f"You bought {sale.qty} x {book.title}")
    return {"left": book.stock}


@app.get("/stats")
async def stats(db: DB):
    return {"books": await db.scalar(select(func.count(Book.id)))}
'''
FILES["factories.py"] = '''
import itertools
from app import Author, Book

_n = itertools.count(1)


async def make_author(session, **over):
    author = Author(**{"name": f"Author {next(_n)}", **over})
    session.add(author)
    await session.flush()
    return author


async def make_book(session, **over):
    if "author_id" not in over:
        over["author_id"] = (await make_author(session)).id
    book = Book(**{"title": f"Book {next(_n)}", "stock": 5, **over})
    session.add(book)
    await session.flush()                              # send the INSERT, get the id, stay inside the test transaction
    return book
'''
FILES["conftest.py"] = '''
import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

import app as appmod


@pytest.fixture(scope="session", autouse=True)
async def schema():
    async with appmod.engine.begin() as conn:            # once per test run: a clean schema
        await conn.run_sync(appmod.Base.metadata.drop_all)
        await conn.run_sync(appmod.Base.metadata.create_all)
    yield
    await appmod.engine.dispose()


@pytest.fixture
async def session():
    async with appmod.engine.connect() as conn:
        outer = await conn.begin()                     # 1. the test transaction
        s = AsyncSession(bind=conn, expire_on_commit=False,
                         join_transaction_mode="create_savepoint")   # 2. app commits become SAVEPOINTs
        yield s
        await s.close()
        await outer.rollback()                         # 3. throw away everything the test did


class FakeMailer:
    def __init__(self):
        self.sent = []

    def send(self, to, text):
        self.sent.append((to, text))


@pytest.fixture
def mailer():
    return FakeMailer()


@pytest.fixture
async def client(session, mailer):
    async def same_session():
        yield session
    appmod.app.dependency_overrides[appmod.get_session] = same_session
    appmod.app.dependency_overrides[appmod.get_mailer] = lambda: mailer
    transport = httpx.ASGITransport(app=appmod.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    appmod.app.dependency_overrides.clear()
'''
FILES["test_sell.py"] = '''
import pytest
from factories import make_book


async def test_sell_reduces_stock_and_mails(client, session, mailer):
    book = await make_book(session, title="Dune", stock=3)
    r = await client.post(f"/books/{book.id}/sell", json={"qty": 2, "email": "ann@example.com"})
    assert r.status_code == 200 and r.json() == {"left": 1}
    assert mailer.sent == [("ann@example.com", "You bought 2 x Dune")]


async def test_not_enough_stock_is_409(client, session, mailer):
    book = await make_book(session, stock=1)
    r = await client.post(f"/books/{book.id}/sell", json={"qty": 5, "email": "ann@example.com"})
    assert r.status_code == 409
    assert mailer.sent == []


@pytest.mark.parametrize("n", [0, 1, 3])
async def test_every_test_starts_empty(client, session, n):
    for _ in range(n):
        await make_book(session)
    assert (await client.get("/stats")).json() == {"books": n}


async def test_unknown_book_is_404(client):
    r = await client.post("/books/999/sell", json={"qty": 1, "email": "x@example.com"})
    assert r.status_code == 404
'''
FILES["pytest.ini"] = '''
[pytest]
asyncio_mode = auto
asyncio_default_fixture_loop_scope = session
asyncio_default_test_loop_scope = session
'''

folder = tempfile.mkdtemp()
for name, text in FILES.items():
    with open(os.path.join(folder, name), "w") as f:
        f.write(text)
result = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider"], cwd=folder,
                        capture_output=True, text=True)
for line in result.stdout.splitlines():
    if "::" in line or " passed" in line or " failed" in line or "Error" in line:
        print(line.split(" [")[0].replace(folder + os.sep, "").rstrip())

# after the run: did the tests leave anything behind in the real database?
check = """
import asyncio, app
from sqlalchemy import text
async def main():
    async with app.engine.connect() as c:
        print("rows left in book after the suite:", (await c.execute(text("SELECT count(*) FROM book"))).scalar_one())
    await app.engine.dispose()
asyncio.run(main())
"""
print(subprocess.run([sys.executable, "-c", check], cwd=folder, capture_output=True, text=True).stdout.strip())
