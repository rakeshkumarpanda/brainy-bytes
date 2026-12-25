# 3.5 Replication
# Program "waiting.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# What a commit waits for. A standby that is slow at carrying out, and one that has stopped answering.
import os
import signal
import threading
import time

from cluster import Cluster, one, wait_for

c = Cluster(["primary", "standby"])
try:
    c.primary("primary")
    c.standby("standby", "primary")
    db, watcher, standby = c.connect("primary"), c.connect("primary"), c.connect("standby")
    db.execute("CREATE TABLE orders (id int PRIMARY KEY)")
    db.execute("ALTER SYSTEM SET synchronous_standby_names = 'standby'")     # from now on, commits wait for it
    db.execute("SELECT pg_reload_conf()")
    while one(watcher, "SELECT sync_state FROM pg_stat_replication") != "sync":
        time.sleep(0.05)

    def order(n, level):
        db.execute(f"SET synchronous_commit = '{level}'")
        db.execute("INSERT INTO orders VALUES (%s)", (n,))
        here = one(watcher, "SELECT pg_current_wal_flush_lsn()")
        has_log = one(standby, "SELECT pg_last_wal_receive_lsn() >= %s::pg_lsn", here)
        visible = one(standby, "SELECT count(*) = 1 FROM orders WHERE id = %s", n)
        print(f"   order {n}, {level:12s} confirmed. In the log of the standby: {has_log}, visible there: {visible}")

    print("the standby receives, but is held back in carrying out")
    wait_for(standby, one(db, "SELECT pg_current_wal_lsn()"))
    standby.execute("SELECT pg_wal_replay_pause()")
    order(1, "on")
    standby.execute("SELECT pg_wal_replay_resume()")
    print("the standby is healthy again")
    order(2, "remote_apply")

    print("the standby is frozen, and the connection still looks open")
    receiver = one(standby, "SELECT pid FROM pg_stat_wal_receiver")
    os.kill(receiver, signal.SIGSTOP)
    order(3, "local")

    def patience():
        time.sleep(2)
        what = one(watcher, "SELECT wait_event FROM pg_stat_activity WHERE pid = %s", db.info.backend_pid)
        print("   order 4 is still waiting after 2 seconds, for", what)
        watcher.execute("SELECT pg_cancel_backend(%s)", (db.info.backend_pid,))

    db.add_notice_handler(lambda n: print("   warning:", n.message_detail))
    threading.Thread(target=patience).start()
    order(4, "on")
    os.kill(receiver, signal.SIGCONT)
finally:
    c.close()
