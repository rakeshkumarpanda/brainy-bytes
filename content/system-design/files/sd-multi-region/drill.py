# 7.5 Several regions and disaster recovery
# Program "drill.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Three backups lie in the cupboard, and all three files exist. Only one of them can save the shop.
import os, shutil, subprocess, tempfile
import psycopg

DSN = os.environ.get("SD_PG_DSN", "dbname=postgres")
folder = tempfile.mkdtemp(prefix="drill-")
db = psycopg.connect(DSN, autocommit=True)
db.execute("CREATE TABLE customer (id int PRIMARY KEY, name text)")
db.execute("CREATE TABLE orders (id int PRIMARY KEY, customer int REFERENCES customer, cents int)")
db.execute("INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 500) n")
db.execute("INSERT INTO orders SELECT n, 1 + n % 500, n % 900 FROM generate_series(1, 20000) n")

def dump(name, *options):
    path = f"{folder}/{name}.dump"
    subprocess.run(["pg_dump", "-Fc", "-d", DSN, "-f", path, *options], check=True)
    return path

files = [dump("good"), dump("broken"), dump("partial", "--table=customer")]     # the last one forgets a table
with open(files[1], "r+b") as f:
    f.truncate(os.path.getsize(files[1]) * 6 // 10)       # the disk was full, or the network broke off

def drill(path):
    """Restore into an empty database, then ask it questions."""
    db.execute("CREATE DATABASE drill_room")
    try:
        room_dsn = psycopg.conninfo.make_conninfo(DSN, dbname="drill_room")
        done = subprocess.run(["pg_restore", "--exit-on-error", "-d", room_dsn, path], capture_output=True, text=True)
        if done.returncode:
            return "FAIL  pg_restore: " + done.stderr.strip().splitlines()[-1].split("error: ")[-1]
        with psycopg.connect(room_dsn) as room:
            for table in ("customer", "orders"):
                if not room.execute("SELECT to_regclass(%s)", (table,)).fetchone()[0]:
                    return f"FAIL  the table {table} is missing"
                want = db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                have = room.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                if have < want * 0.95:
                    return f"FAIL  {table}: {have} of {want} rows"
            n, cents = room.execute("SELECT count(*), sum(cents) FROM orders").fetchone()
        return f"PASS  {n} orders worth {cents} cents"
    finally:
        db.execute("DROP DATABASE drill_room WITH (FORCE)")

for path in files:
    size = "yes" if os.path.getsize(path) else "no"
    print(f"{os.path.basename(path):13s} exists: yes   not empty: {size}   drill: {drill(path)}")
shutil.rmtree(folder)
