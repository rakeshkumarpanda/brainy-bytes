# 3.1 Database basics for design
# Program "transfer.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Move 500 rupees from Asha to Bilal while the program fails in the middle, without and with a transaction.
import os

import psycopg

DSN = os.environ.get("SD_PG_DSN", "host=127.0.0.1 user=postgres dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)                  # autocommit: every statement is saved at once
other = psycopg.connect(DSN, autocommit=True)               # somebody else, looking at the same table
db.execute("CREATE TABLE account (owner text PRIMARY KEY, balance integer NOT NULL CHECK (balance >= 0))")


def fill():
    db.execute("DELETE FROM account")
    db.execute("INSERT INTO account VALUES ('Asha', 2000), ('Bilal', 300)")


def show(who, label):
    rows = dict(who.execute("SELECT owner, balance FROM account ORDER BY owner").fetchall())
    print(f"  {label:32s} {rows}  total {sum(rows.values())}")


def transfer(amount, crash):
    db.execute("UPDATE account SET balance = balance - %s WHERE owner = 'Asha'", (amount,))
    show(other, "another user sees in the middle")
    if crash:
        raise RuntimeError("the program stopped here")
    db.execute("UPDATE account SET balance = balance + %s WHERE owner = 'Bilal'", (amount,))


print("without a transaction")
fill()
try:
    transfer(500, crash=True)
except RuntimeError as e:
    print("  error:", e)
show(other, "afterwards")

print("with a transaction")
fill()
try:
    with db.transaction():                                  # BEGIN ... then COMMIT, or ROLLBACK on an error
        transfer(500, crash=True)
except RuntimeError as e:
    print("  error:", e)
show(other, "afterwards")

print("with a transaction and no failure")
with db.transaction():
    transfer(500, crash=False)
show(other, "afterwards")

print("a transfer that breaks a rule")
try:
    with db.transaction():
        transfer(9000, crash=False)
except psycopg.Error as e:
    print("  refused:", e.diag.message_primary)
show(other, "afterwards")
