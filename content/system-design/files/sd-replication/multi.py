# 3.5 Replication
# Program "multi.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two servers that both accept writes, each one a subscriber of the other. The line between them is cut for a while.
import time

from cluster import Cluster, one

c = Cluster(["delhi", "london"])
try:
    for name in ("delhi", "london"):
        c.primary(name, wal_level="logical")
    delhi, london = c.connect("delhi"), c.connect("london")
    for name, db in (("delhi", delhi), ("london", london)):
        db.execute("CREATE TABLE note (id int PRIMARY KEY, words text)")
        db.execute("INSERT INTO note VALUES (1, 'draft')")
        db.execute("CREATE PUBLICATION changes FOR TABLE note")
    for me, db, other in (("delhi", delhi, "london"), ("london", london, "delhi")):
        db.execute(f"CREATE SUBSCRIPTION from_{other} CONNECTION 'host=127.0.0.1 port={c.port[other]} user=postgres dbname=postgres' "
                   "PUBLICATION changes WITH (copy_data = false, origin = none)")      # none: do not send on what came from others

    def words(db, n):
        row = db.execute("SELECT words FROM note WHERE id = %s", (n,)).fetchone()
        return row and row[0]

    def until(test):
        for _ in range(400):
            if test():
                return True
            time.sleep(0.05)
        return False

    delhi.execute("INSERT INTO note VALUES (2, 'from Delhi')")
    london.execute("INSERT INTO note VALUES (3, 'from London')")
    until(lambda: words(london, 2) and words(delhi, 3))
    print("both write, no quarrel:  Delhi has", words(delhi, 3), "/ London has", words(london, 2))

    def line(state):
        delhi.execute(f"ALTER SUBSCRIPTION from_london {state}")
        london.execute(f"ALTER SUBSCRIPTION from_delhi {state}")
        want = 0 if state == "DISABLE" else 1
        for db in (delhi, london):
            until(lambda: one(db, "SELECT count(*) FROM pg_stat_subscription WHERE pid IS NOT NULL") == want)

    line("DISABLE")
    delhi.execute("UPDATE note SET words = 'Delhi version' WHERE id = 1")
    london.execute("UPDATE note SET words = 'London version' WHERE id = 1")
    line("ENABLE")
    until(lambda: words(delhi, 1) == "London version" and words(london, 1) == "Delhi version")
    time.sleep(1)
    print("the same note, changed on both sides while the line was cut")
    print("   Delhi now says: ", words(delhi, 1))
    print("   London now says:", words(london, 1))

    line("DISABLE")
    delhi.execute("INSERT INTO note VALUES (4, 'four from Delhi')")
    london.execute("INSERT INTO note VALUES (4, 'four from London')")
    delhi.execute("INSERT INTO note VALUES (5, 'five from Delhi')")
    delhi.execute("ALTER SUBSCRIPTION from_london ENABLE")
    london.execute("ALTER SUBSCRIPTION from_delhi ENABLE")
    until(lambda: one(london, "SELECT apply_error_count FROM pg_stat_subscription_stats") > 0)
    print("the same new number on both sides")
    print("   errors counted in London:", one(london, "SELECT apply_error_count > 0 FROM pg_stat_subscription_stats"))
    print("   note 5 arrived in London:", words(london, 5))
finally:
    c.close()
