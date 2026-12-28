# 3.5 Replication
# Program "failover.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A failover that loses orders, two primaries at the same time, and the repair with pg_rewind.
import re

from cluster import Cluster, one, wait_for

c = Cluster(["east", "west"])
try:
    c.primary("east", wal_keep_size="256MB")
    c.standby("west", "east")
    east, west = c.connect("east"), c.connect("west")
    east.execute("CREATE TABLE orders (id int PRIMARY KEY, what text)")
    for n, what in enumerate(("tea", "rice", "salt"), 1):
        east.execute("INSERT INTO orders VALUES (%s, %s)", (n, what))
    wait_for(west, one(east, "SELECT pg_current_wal_lsn()"))

    def orders(db):
        return " ".join(f"{i}:{w}" for i, w in db.execute("SELECT id, what FROM orders ORDER BY id"))

    # the line between the two is cut. West stops receiving, and both keep running.
    west.execute("ALTER SYSTEM SET primary_conninfo = ''")
    west.execute("SELECT pg_reload_conf()")
    while one(west, "SELECT count(*) FROM pg_stat_wal_receiver"):
        pass
    east.execute("INSERT INTO orders VALUES (4, 'lamp')")
    east.execute("INSERT INTO orders VALUES (5, 'pen')")
    print("east has confirmed:   ", orders(east))

    c.promote("west")                                        # the watchman cannot reach east, so west takes over
    west.execute("INSERT INTO orders VALUES (4, 'soap')")
    west.execute("INSERT INTO orders VALUES (5, 'milk')")
    east.execute("INSERT INTO orders VALUES (6, 'cup')")     # some customers still reach east
    print("two primaries:   east ", orders(east))
    print("                 west ", orders(west))
    print("still a standby? east ", one(east, "SELECT pg_is_in_recovery()"), " west", one(west, "SELECT pg_is_in_recovery()"))

    a, b = (dict(db.execute("SELECT id, what FROM orders").fetchall()) for db in (east, west))
    print("one number, two orders:", [i for i in a if i in b and a[i] != b[i]], " only in east:", [i for i in a if i not in b])

    # the repair: east has to follow west. The orders that only east knows were saved in a above.
    c.stop("east")
    said = c.run("pg_rewind", "-D", c.dir("east"), "-R", "--source-server",
                 f"host=127.0.0.1 port={c.port['west']} user=postgres dbname=postgres")
    print("pg_rewind:            ", "they diverged on", re.search(r"timeline \d+", said).group(), "/", said.splitlines()[-1].split(": ")[-1])
    c.start("east")
    east = c.connect("east")
    wait_for(east, one(west, "SELECT pg_current_wal_lsn()"))
    print("after it:        east ", orders(east))
    print("still a standby? east ", one(east, "SELECT pg_is_in_recovery()"))
finally:
    c.close()
