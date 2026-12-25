# 7.5 Several regions and disaster recovery
# Program "pitr.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A wrong DELETE, an obedient replica, and a journey back in time. Three real Postgres 16 servers.
import os, shutil, subprocess, tempfile, time
import psycopg

BIN = os.environ.get("SD_PG_BIN", "/usr/lib/postgresql/16/bin")
PORTS = [int(p) for p in os.environ.get("SD_PG_PORTS", "5522 5523 5524").split()]
AS = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
home = tempfile.mkdtemp(prefix="pitr-", dir="/tmp")
os.chmod(home, 0o777)
archive = home + "/archive"
os.mkdir(archive)
os.chmod(archive, 0o777)
SHOP = f"host=127.0.0.1 port={PORTS[0]} user=postgres"

def tool(name, *args):
    out = subprocess.run([*AS, f"{BIN}/{name}", *args], cwd="/tmp", stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if out.returncode:
        raise RuntimeError(out.stdout)

def start(name, port, **settings):
    with open(f"{home}/{name}/postgresql.auto.conf", "a") as f:
        for key, value in dict(port=port, listen_addresses="127.0.0.1", unix_socket_directories="/tmp", **settings).items():
            f.write(f"{key} = '{value}'\n")
    tool("pg_ctl", "-D", f"{home}/{name}", "-w", "-l", f"{home}/{name}.log", "start")
    return psycopg.connect(f"host=127.0.0.1 port={port} user=postgres dbname=postgres", autocommit=True)

def one(db, sql, *args):
    return db.execute(sql, args).fetchone()[0]

def orders(db):
    return one(db, "SELECT count(*) FROM orders")

def add(db, n):
    db.execute("INSERT INTO orders (item) SELECT 'tea' FROM generate_series(1, %s)", (n,))

try:
    tool("initdb", "-D", f"{home}/shop", "-U", "postgres", "-A", "trust")
    shop = start("shop", PORTS[0], archive_mode="on", archive_command=f"test ! -f {archive}/%f && cp %p {archive}/%f")
    shop.execute("CREATE TABLE orders (id serial PRIMARY KEY, item text)")
    add(shop, 1000)
    tool("pg_basebackup", "-D", f"{home}/nightly", "-c", "fast", "-d", SHOP)
    print("night:     base backup taken with", orders(shop), "orders")
    tool("pg_basebackup", "-D", f"{home}/replica", "-R", "-c", "fast", "-d", SHOP)
    replica = start("replica", PORTS[1], archive_mode="off")

    add(shop, 250)
    good = one(shop, "SELECT clock_timestamp()")                # we note the time, as a log of the app would
    time.sleep(0.2)
    print("day:       the shop has", orders(shop), "orders")
    shop.execute("DELETE FROM orders")                          # somebody forgot the WHERE
    time.sleep(0.5)
    print("accident:  the shop has", orders(shop), "orders, the replica has", orders(replica))

    wal = one(shop, "SELECT pg_walfile_name(pg_switch_wal())")  # close the current log file, so that it is archived
    while not os.path.exists(f"{archive}/{wal}"):
        time.sleep(0.1)
    open(f"{home}/nightly/recovery.signal", "w").close()        # this empty file means: recover first
    back = start("nightly", PORTS[2], archive_mode="off", restore_command=f"cp {archive}/%f %p",
                 recovery_target_time=good.isoformat(), recovery_target_action="promote")
    while one(back, "SELECT pg_is_in_recovery()"):
        time.sleep(0.1)
    print("restored:  the new server has", orders(back), "orders")
    add(back, 1)
    print("and it takes new orders again:", orders(back))
finally:
    for name in ("shop", "replica", "nightly"):
        try:
            tool("pg_ctl", "-D", f"{home}/{name}", "-m", "immediate", "stop")
        except RuntimeError:
            pass
    shutil.rmtree(home, ignore_errors=True)
