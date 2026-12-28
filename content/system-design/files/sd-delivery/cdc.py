# 5.2 Idempotency, the outbox, CDC and exactly once
# Program "cdc.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Reading the changes of a real Postgres out of its log, with a logical replication slot.
import os, shutil, subprocess, tempfile
import psycopg

BIN = os.environ.get("SD_PG_BIN", "/usr/lib/postgresql/16/bin")
PORT = os.environ.get("SD_PG_PORTS", "5522").split()[0]
AS = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
home = tempfile.mkdtemp(prefix="pg-cdc-", dir="/tmp")
os.chmod(home, 0o777)


def tool(name, *args):
    subprocess.run([*AS, f"{BIN}/{name}", "-D", f"{home}/data", *args], cwd="/tmp", check=True, stdout=subprocess.DEVNULL)


def one(sql):
    return db.execute(sql).fetchone()[0]


def changes(how, slot="search"):
    """peek only looks, get also moves the place of the slot"""
    rows = db.execute(f"SELECT data FROM pg_logical_slot_{how}_changes('{slot}', NULL, NULL, 'include-xids', '0')")
    return [r[0].replace("table public.", "") for r in rows if r[0] not in ("BEGIN", "COMMIT")]


try:
    tool("initdb", "-U", "postgres", "-A", "trust")
    tool("pg_ctl", "-w", "-l", f"{home}/log", "-o", f"-p {PORT} -k /tmp -c wal_level=logical -c max_slot_wal_keep_size=64MB", "start")
    link = f"host=127.0.0.1 port={PORT} user=postgres"
    db, other = psycopg.connect(link, autocommit=True), psycopg.connect(link)
    db.execute("CREATE TABLE product (id int PRIMARY KEY, name text, rupees int)")
    db.execute("SELECT pg_create_logical_replication_slot('search', 'test_decoding')")

    other.execute("INSERT INTO product VALUES (1, 'tea', 40)")          # begins first, commits last
    db.execute("INSERT INTO product VALUES (2, 'rice', 90)")
    other.commit()
    db.execute("UPDATE product SET rupees = 42 WHERE id = 1")
    other.execute("INSERT INTO product VALUES (3, 'gold', 9999)")
    other.rollback()                                                     # never happened
    db.execute("DELETE FROM product WHERE id = 2")
    print(*changes("peek"), sep="\n")

    print("crash before the place was saved, so again:", len(changes("peek")), "changes")
    print("handled and saved:", len(changes("get")), "changes, then:", len(changes("get")))

    kept = "SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)::bigint / 1000000 FROM pg_replication_slots"
    print("log kept for the reader:", one(kept), "MB")
    for step in range(3):                                                # the reader is away, the shop is busy
        db.execute("INSERT INTO product SELECT n, repeat('x', 200), 1 FROM generate_series(%s::int, %s::int) n",
                   (step * 100000 + 10, step * 100000 + 100009))
        db.execute("CHECKPOINT")
        print("reader is away, kept:", one(kept), "MB, state:", one("SELECT wal_status FROM pg_replication_slots"))
    changes("get")                                                       # the reader comes back
except psycopg.Error as e:
    print("Postgres says:", e)
finally:
    tool("pg_ctl", "-m", "immediate", "stop")
    shutil.rmtree(home)
