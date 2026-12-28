# 4.5 Isolation anomalies and distributed transactions
# Program "twophase.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A transfer between two real Postgres servers, and a coordinator that dies at the worst moment.
import os
import shutil
import subprocess
import tempfile

import psycopg

BIN = os.environ.get("SD_PG_BIN", "/usr/lib/postgresql/16/bin")
PORT = dict(zip(("delhi", "london"), map(int, os.environ.get("SD_PG_PORTS", "5522 5523").split())))
AS = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
home = tempfile.mkdtemp(prefix="pg-two-", dir="/tmp")
os.chmod(home, 0o777)


def tool(name, *args):
    subprocess.run([*AS, f"{BIN}/{name}", *args], cwd="/tmp", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, check=True)


def connect(bank, **more):
    return psycopg.connect(host="127.0.0.1", port=PORT[bank], user="postgres", dbname="postgres", autocommit=True, **more)


def show(text):
    money = {b: connect(b).execute("SELECT money FROM account").fetchone()[0] for b in PORT}
    waiting = {b: [r[0] for r in connect(b).execute("SELECT gid FROM pg_prepared_xacts")] for b in PORT}
    print(f"{text}\n   money {money}, sum {sum(money.values())}, prepared {waiting}")


def vote(bank, change, name):
    """Phase 1. Do the work and promise. After this, the bank can no longer say no."""
    c = connect(bank)
    c.execute("BEGIN")
    c.execute("UPDATE account SET money = money + %s", (change,))
    c.execute(f"PREPARE TRANSACTION '{name}'")
    c.close()


try:
    for bank in PORT:
        tool("initdb", "-D", f"{home}/{bank}", "-U", "postgres", "-A", "trust")
        with open(f"{home}/{bank}/postgresql.auto.conf", "a") as f:
            f.write(f"port = {PORT[bank]}\nunix_socket_directories = '/tmp'\nmax_prepared_transactions = 10\n")
        tool("pg_ctl", "-D", f"{home}/{bank}", "-w", "-l", f"{home}/{bank}.log", "start")
        connect(bank).execute("CREATE TABLE account (money int CHECK (money >= 0))")
        connect(bank).execute("INSERT INTO account VALUES (100)")
    show("at the beginning")

    vote("delhi", -30, "t1"), vote("london", +30, "t1")
    show("both have promised, nothing is visible yet")
    for bank in PORT:
        connect(bank).execute("COMMIT PREPARED 't1'")
    show("both have carried it out")

    vote("london", +500, "t2")
    try:
        vote("delhi", -500, "t2")
    except psycopg.errors.CheckViolation:
        print("Delhi votes no, there is not enough money")
        connect("london").execute("ROLLBACK PREPARED 't2'")
    show("so London takes it back")

    decided = []                                # the log of the coordinator, on a disk in real life
    vote("delhi", -20, "t3"), vote("london", +20, "t3")
    decided.append("t3")                        # the moment of the decision
    connect("delhi").execute("COMMIT PREPARED 't3'")
    show("the coordinator dies after telling only Delhi")

    try:
        connect("london", options="-c lock_timeout=300").execute("UPDATE account SET money = money + 1")
    except psycopg.errors.LockNotAvailable as e:
        print("another customer in London:", e.diag.message_primary)
    tool("pg_ctl", "-D", f"{home}/london", "-w", "-m", "immediate", "-l", f"{home}/london.log", "restart")
    show("London crashes and starts again, and its promise is still there")

    for bank in PORT:                           # a new coordinator reads the log
        for (name,) in connect(bank).execute("SELECT gid FROM pg_prepared_xacts").fetchall():
            connect(bank).execute(("COMMIT" if name in decided else "ROLLBACK") + f" PREPARED '{name}'")
    show("a new coordinator reads the log and finishes")
finally:
    for bank in PORT:
        subprocess.run([*AS, f"{BIN}/pg_ctl", "-D", f"{home}/{bank}", "-m", "immediate", "stop"], cwd="/tmp",
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.rmtree(home, ignore_errors=True)
