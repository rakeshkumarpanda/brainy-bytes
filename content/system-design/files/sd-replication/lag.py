# 3.5 Replication
# Program "lag.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One primary and two standbys. One of them is held back, as if it were busy. We look at what a reader sees.
from cluster import Cluster, one, wait_for

c = Cluster(["primary", "near", "far"])
try:
    c.primary("primary")
    c.standby("near", "primary")
    c.standby("far", "primary")
    primary, near, far = (c.connect(n) for n in ("primary", "near", "far"))
    primary.execute("CREATE TABLE comments (id int PRIMARY KEY, name text, words text)")
    start = one(primary, "SELECT pg_current_wal_lsn()")
    wait_for(near, start)
    wait_for(far, start)
    far.execute("SELECT pg_wal_replay_pause()")              # still receives the log, does not carry it out

    def page(server):
        return [w for w, in server.execute("SELECT words FROM comments ORDER BY id")]

    primary.execute("INSERT INTO comments VALUES (1, 'Asha', 'Who has the key?')")
    mine = one(primary, "SELECT pg_current_wal_lsn()")
    wait_for(near, mine)
    print("1. Asha writes, then reloads on far: ", page(far))
    print("2. Bilal opens the page on near:     ", page(near))
    print("   Bilal reloads, now from far:      ", page(far))

    behind = one(primary, "SELECT pg_wal_lsn_diff(%s, %s)", mine, one(far, "SELECT pg_last_wal_replay_lsn()"))
    print("3. far is behind by some bytes:      ", behind > 0)

    def read_after(lsn, servers):
        """Take the first copy that has reached this place in the log, else ask the primary."""
        for name, server in servers:
            if one(server, "SELECT pg_last_wal_replay_lsn() >= %s::pg_lsn", lsn):
                return name, page(server)
        return "primary", page(primary)

    print("4. with a marker, only far to choose:", read_after(mine, [("far", far)]))
    print("   with a marker, both to choose:    ", read_after(mine, [("far", far), ("near", near)]))
    far.execute("SELECT pg_wal_replay_resume()")
    wait_for(far, mine)
    print("5. far has caught up:                ", read_after(mine, [("far", far)]))
finally:
    c.close()
