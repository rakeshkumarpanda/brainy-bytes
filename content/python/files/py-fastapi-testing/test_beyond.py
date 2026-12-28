# 1.3 Testing a FastAPI service on a real database
# Example "test_beyond" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Three things that a rollback per test cannot check: a race between requests, the migrations, and the number of
# queries. The first two need real commits, so they get their own database and clean up themselves.
# Needs a running PostgreSQL. pip install "sqlalchemy[asyncio]" asyncpg "psycopg[binary]" alembic pytest pytest-asyncio
import os
import subprocess
import sys
import tempfile

SHOP = '''
import asyncio
import os
from sqlalchemy import CheckConstraint, ForeignKey, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")
engine = create_async_engine(DATABASE_URL, pool_size=10)
Sessions = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "author"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    books: Mapped[list["Book"]] = relationship()


class Book(Base):
    __tablename__ = "book"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    stock: Mapped[int]
    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"))
    isbn: Mapped[str | None]                           # new in the model, and forgotten in the migration


async def sell_naive(session, book_id):
    book = await session.get(Book, book_id)
    if book.stock < 1:
        return False
    await asyncio.sleep(0.02)
    book.stock -= 1
    await session.commit()
    return True


async def sell(session, book_id):
    done = await session.scalar(update(Book).where(Book.id == book_id, Book.stock >= 1)
                                .values(stock=Book.stock - 1).returning(Book.id))
    await session.commit()
    return done is not None


async def author_page(session):
    authors = await session.scalars(select(Author).options(selectinload(Author.books)))
    return {a.name: len(a.books) for a in authors}
'''
CONFTEST = '''
import pytest
from sqlalchemy import event, text
import shop


@pytest.fixture(scope="session", autouse=True)
async def schema():
    async with shop.engine.begin() as c:
        await c.run_sync(shop.Base.metadata.create_all)
    yield
    async with shop.engine.begin() as c:
        await c.run_sync(shop.Base.metadata.drop_all)
    await shop.engine.dispose()


@pytest.fixture
async def committed():
    """For tests that need real commits. It empties the tables afterwards."""
    yield shop.Sessions
    async with shop.engine.begin() as c:
        await c.execute(text("TRUNCATE author, book RESTART IDENTITY CASCADE"))


@pytest.fixture
def statements():
    seen = []
    def note(conn, cursor, sql, *rest):
        seen.append(sql)
    event.listen(shop.engine.sync_engine, "before_cursor_execute", note)
    yield seen
    event.remove(shop.engine.sync_engine, "before_cursor_execute", note)
'''
TESTS = '''
import asyncio
import os
import psycopg
import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.operations import Operations
import sqlalchemy as sa
import shop


async def add_books(Sessions, stock, authors=1):
    async with Sessions() as s:
        s.add_all(shop.Author(name=f"A{i}", books=[shop.Book(title=f"T{i}", stock=stock)]) for i in range(authors))
        await s.commit()


@pytest.mark.parametrize("way", [shop.sell_naive, shop.sell])
async def test_ten_buyers_three_books(committed, way):
    await add_books(committed, stock=3)
    async def buyer():
        async with committed() as s:                   # each buyer has an own session, as each request does
            return await way(s, 1)
    sold = sum(await asyncio.gather(*(buyer() for _ in range(10))))
    async with committed() as s:
        left = (await s.get(shop.Book, 1)).stock
    assert (sold, left) == (3, 0)


async def test_author_page_needs_two_queries(committed, statements):
    await add_books(committed, stock=1, authors=20)
    statements.clear()
    async with committed() as s:
        page = await shop.author_page(s)
    assert len(page) == 20
    assert len(statements) == 2


def upgrade(op):                                       # stands for the migration files of the project
    op.create_table("author", sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String, nullable=False))
    op.create_table("book", sa.Column("id", sa.Integer, primary_key=True), sa.Column("title", sa.String, nullable=False),
                    sa.Column("stock", sa.Integer, nullable=False),
                    sa.Column("author_id", sa.Integer, sa.ForeignKey("author.id"), nullable=False))


def test_migrations_match_the_models():
    engine = sa.create_engine(os.environ["DATABASE_URL"].replace("asyncpg", "psycopg"))
    with engine.begin() as c:
        c.execute(sa.text("CREATE SCHEMA fresh"))      # an empty place, as a new database would be
        c.execute(sa.text("SET LOCAL search_path TO fresh"))
        context = MigrationContext.configure(c)
        upgrade(Operations(context))
        missing = [f"{d[0]} {d[2]}.{d[3].name}" for d in compare_metadata(context, shop.Base.metadata)]
        c.execute(sa.text("DROP SCHEMA fresh CASCADE"))
    engine.dispose()
    assert missing == []
'''
INI = "[pytest]\nasyncio_mode = auto\nasyncio_default_fixture_loop_scope = session\nasyncio_default_test_loop_scope = session\n"
folder = tempfile.mkdtemp()
for name, body in {"shop.py": SHOP, "conftest.py": CONFTEST, "test_beyond.py": TESTS, "pytest.ini": INI}.items():
    with open(os.path.join(folder, name), "w") as f:
        f.write(body)
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/bookshop")
r = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", "--tb=short"], cwd=folder,
                   capture_output=True, text=True)
for line in r.stdout.splitlines():
    if "::" in line and "%" in line:
        print(line.split("::")[1].rsplit("[", 1)[0].strip())
    elif line.startswith("E   ") and "Error" in line:
        print("      " + line[4:].strip())
    elif " passed" in line:
        print(line.split(" in ")[0].strip("= "))
