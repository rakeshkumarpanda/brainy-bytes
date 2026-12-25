# 4.5 Isolation anomalies and distributed transactions
# Program "levels.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Five accidents, played at all levels on a real Postgres. Which ones are possible, and what stops the others?
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres user=postgres host=127.0.0.1")
LEVELS = ["READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"]


def number(c, sql):
    return c.execute(sql).fetchone()[0]


def dirty_read(a, b):
    a.execute("UPDATE account SET money = 0 WHERE name = 'asha'")
    seen = number(b, "SELECT money FROM account WHERE name = 'asha'")
    a.rollback()
    return seen == 0


def second_look(a, b):
    first = number(b, "SELECT money FROM account WHERE name = 'asha'")
    a.execute("UPDATE account SET money = 50 WHERE name = 'asha'")
    a.commit()
    return number(b, "SELECT money FROM account WHERE name = 'asha'") != first


def phantom(a, b):
    first = number(b, "SELECT count(*) FROM account")
    a.execute("INSERT INTO account VALUES ('chen', 10)")
    a.commit()
    return number(b, "SELECT count(*) FROM account") != first


def lost_update(a, b):
    x = number(a, "SELECT money FROM account WHERE name = 'asha'")
    y = number(b, "SELECT money FROM account WHERE name = 'asha'")
    a.execute("UPDATE account SET money = %s WHERE name = 'asha'", (x + 10,))
    a.commit()
    b.execute("UPDATE account SET money = %s WHERE name = 'asha'", (y + 10,))
    b.commit()
    return number(a, "SELECT money FROM account WHERE name = 'asha'") != 120


def write_skew(a, b):
    """Rule: both accounts together never below 0. Each one checks the sum and then takes 150 from its own account."""
    total = "SELECT sum(money) FROM account"
    fine_a, fine_b = number(a, total) >= 150, number(b, total) >= 150
    if fine_a:
        a.execute("UPDATE account SET money = money - 150 WHERE name = 'asha'")
    if fine_b:
        b.execute("UPDATE account SET money = money - 150 WHERE name = 'bilal'")
    a.commit()
    b.commit()
    return number(a, total) < 0


setup = psycopg.connect(DSN, autocommit=True)
accidents = [dirty_read, second_look, phantom, lost_update, write_skew]
print(f"{'':17s}" + "".join(f"{f.__name__:>13s}" for f in accidents))
for level in LEVELS:
    row = []
    for accident in accidents:
        setup.execute("DROP TABLE IF EXISTS account")
        setup.execute("CREATE TABLE account (name text PRIMARY KEY, money int)")
        setup.execute("INSERT INTO account VALUES ('asha', 100), ('bilal', 100)")
        a, b = (psycopg.connect(DSN) for _ in "ab")
        for c in (a, b):
            c.execute("SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL " + level)
            c.commit()
        try:
            row.append("happens" if accident(a, b) else "no")
        except psycopg.errors.SerializationFailure:
            row.append("refused")
        a.close(), b.close()
    print(f"{level:17s}" + "".join(f"{r:>13s}" for r in row))
