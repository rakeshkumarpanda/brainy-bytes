# 1.3 Testing a FastAPI service on a real database
# Example "test_speed" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# How long does it take to give every test a clean database? Four ways, measured on the same PostgreSQL.
# Needs a running PostgreSQL whose user may create databases. pip install asyncpg
import asyncio
import os
import time
from urllib.parse import urlsplit

import asyncpg

PG_DSN = os.environ.get("PG_DSN", "postgresql://postgres:postgres@localhost:5432/bookshop")
TABLES = 20
SCHEMA = "".join(f"CREATE TABLE t{i} (id serial PRIMARY KEY, title text UNIQUE, n int);" for i in range(TABLES))
DROP = "DROP TABLE " + ", ".join(f"t{i}" for i in range(TABLES))
TRUNCATE = "TRUNCATE " + ", ".join(f"t{i}" for i in range(TABLES)) + " RESTART IDENTITY"


async def one_test(conn):                                    # what the test itself does: a few small statements
    for i in range(5):
        await conn.execute(f"INSERT INTO t{i} (title, n) VALUES ('Dune', 1)")
        await conn.fetchval(f"SELECT count(*) FROM t{i}")


async def measure(work, times):
    start = time.perf_counter()
    for _ in range(times):
        await work()
    return (time.perf_counter() - start) / times * 1000


async def main():
    conn = await asyncpg.connect(PG_DSN)
    admin_dsn = PG_DSN.replace(urlsplit(PG_DSN).path, "/postgres")
    admin = await asyncpg.connect(admin_dsn)

    async def new_tables():
        await conn.execute(SCHEMA)
        await one_test(conn)
        await conn.execute(DROP)

    async def template():
        await admin.execute("CREATE DATABASE copy_db TEMPLATE template_db")
        c = await asyncpg.connect(PG_DSN.replace(urlsplit(PG_DSN).path, "/copy_db"))
        await one_test(c)
        await c.close()
        await admin.execute("DROP DATABASE copy_db")

    async def truncate():
        await one_test(conn)
        await conn.execute(TRUNCATE)

    async def rollback():
        tx = conn.transaction()
        await tx.start()
        await one_test(conn)
        await tx.rollback()

    await admin.execute("CREATE DATABASE template_db")
    t = await asyncpg.connect(PG_DSN.replace(urlsplit(PG_DSN).path, "/template_db"))
    await t.execute(SCHEMA)
    await t.close()
    result = {"copy a template database": await measure(template, 10), "create and drop tables": await measure(new_tables, 20)}
    await conn.execute(SCHEMA)
    result["TRUNCATE afterwards"] = await measure(truncate, 20)
    result["ROLLBACK afterwards"] = await measure(rollback, 100)
    await admin.execute("DROP DATABASE template_db")
    print(f"{'one test with ' + str(TABLES) + ' tables':<28}{'ms':>7}{'for 1,000 tests':>18}")
    for name, ms in result.items():
        print(f"{name:<28}{ms:>7.1f}{ms:>16.1f} s")
    await conn.close()
    await admin.close()


asyncio.run(main())
