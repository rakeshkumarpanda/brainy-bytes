# 8.7 Design payments, a wallet and a stock exchange
# Program "ledger.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A wallet on a double entry ledger, in a real Postgres. The database itself refuses money that comes from nowhere.
import os
import random
import threading

import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
db = psycopg.connect(DSN, autocommit=True)
db.execute("""
    CREATE TABLE account (name text PRIMARY KEY, balance bigint NOT NULL DEFAULT 0, may_go_below_zero bool NOT NULL,
                          CHECK (may_go_below_zero OR balance >= 0));
    CREATE TABLE entry (transfer bigint NOT NULL, account text NOT NULL REFERENCES account, amount bigint NOT NULL, note text);
    CREATE FUNCTION adds_up() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        IF (SELECT sum(amount) FROM entry WHERE transfer = NEW.transfer) <> 0 THEN
            RAISE EXCEPTION 'transfer % does not add up to zero', NEW.transfer;
        END IF;
        RETURN NULL;
    END $$;
    CREATE CONSTRAINT TRIGGER adds_up AFTER INSERT ON entry DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION adds_up();
    CREATE INDEX ON entry (transfer);
    CREATE RULE no_update AS ON UPDATE TO entry DO INSTEAD NOTHING;
    CREATE RULE no_delete AS ON DELETE TO entry DO INSTEAD NOTHING;
    INSERT INTO account (name, may_go_below_zero) VALUES
        ('bank', true), ('asha', false), ('bela', false), ('chen', false), ('shop', false), ('fees', false);
""")


def transfer(con, number, lines, note):
    """lines: account -> amount in paise. Plus means the account gets it, minus means it gives it."""
    with con.transaction():
        for name in sorted(lines):                             # always in the same order, so no deadlock
            con.execute("UPDATE account SET balance = balance + %s WHERE name = %s", (lines[name], name))
            con.execute("INSERT INTO entry VALUES (%s, %s, %s, %s)", (number, name, lines[name], note))


def balances():
    return ", ".join(f"{n} {b / 100:.2f}" for n, b in db.execute("SELECT name, balance FROM account ORDER BY name"))


transfer(db, 1, {"bank": -100_000, "asha": 100_000}, "Asha loads her wallet")
transfer(db, 2, {"asha": -45_000, "shop": 44_100, "fees": 900}, "teapot, 2 percent fee")
print(balances())

for number, lines in ((3, {"asha": -90_000, "shop": 90_000}), (4, {"asha": -100, "shop": 99})):
    try:
        transfer(db, number, lines, "wrong")
    except psycopg.Error as e:
        print(f"transfer {number} refused:", str(e).split("\n")[0].replace('new row for relation "account" violates ', ""))

transfer(db, 5, {"shop": -44_100, "fees": -900, "asha": 45_000}, "takes back transfer 2")
print(balances())


def busy(seed):
    dice = random.Random(seed)
    with psycopg.connect(DSN, autocommit=True) as con:
        for n in range(100):
            a, b = dice.sample(["asha", "bela", "chen"], 2)
            try:
                amount = dice.randrange(1, 30_000)
                transfer(con, 1000 * seed + n, {a: -amount, b: amount}, "between friends")
            except psycopg.errors.CheckViolation:
                pass                                           # not enough money, nothing happened


crowd = [threading.Thread(target=busy, args=(s,)) for s in range(1, 9)]
for t in crowd:
    t.start()
for t in crowd:
    t.join()
total, lowest = db.execute("SELECT sum(balance), min(balance) FILTER (WHERE name <> 'bank') FROM account").fetchone()
wrong = db.execute("""SELECT count(*) FROM account a WHERE balance <>
                      (SELECT coalesce(sum(amount), 0) FROM entry e WHERE e.account = a.name)""").fetchone()[0]
print("after 800 attempts by 8 threads: sum of all accounts", total)
print("any wallet below zero?", lowest < 0, "  balances that do not match their entries:", wrong)
