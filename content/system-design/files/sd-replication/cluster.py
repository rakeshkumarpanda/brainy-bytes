# 3.5 Replication
# Program "cluster.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Starts and stops a small family of Postgres 16 servers: one primary and up to two standbys. The other programs import it.
import os, shutil, subprocess, tempfile, time
import psycopg

BIN = os.environ.get("SD_PG_BIN", "/usr/lib/postgresql/16/bin")
PORTS = [int(p) for p in os.environ.get("SD_PG_PORTS", "5522 5523 5524").split()]
AS = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []

class Cluster:
    def __init__(self, names):
        self.home = tempfile.mkdtemp(prefix="pg-family-", dir="/tmp")
        os.chmod(self.home, 0o777)
        self.port = dict(zip(names, PORTS))

    def run(self, tool, *args):
        out = subprocess.run([*AS, f"{BIN}/{tool}", *args], cwd="/tmp", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True)
        if out.returncode:
            raise RuntimeError(out.stdout)
        return out.stdout

    def dir(self, name):
        return f"{self.home}/{name}"

    def start(self, name, **settings):
        with open(self.dir(name) + "/postgresql.auto.conf", "a") as f:
            for key, value in dict(port=self.port[name], **settings).items():
                f.write(f"{key} = '{value}'\n")
        self.run("pg_ctl", "-D", self.dir(name), "-w", "-l", self.dir(name) + ".log", "start")

    def primary(self, name, **settings):
        self.run("initdb", "-D", self.dir(name), "-U", "postgres", "-A", "trust")
        self.start(name, listen_addresses="127.0.0.1", unix_socket_directories="/tmp", wal_log_hints="on", **settings)

    def standby(self, name, source, **settings):
        # copies all files of the running primary, and -R writes down where to stream from
        self.run("pg_basebackup", "-D", self.dir(name), "-R", "-X", "stream", "-c", "fast", "-d",
                 f"host=127.0.0.1 port={self.port[source]} user=postgres application_name={name}")
        self.start(name, **settings)

    def stop(self, name, how="fast"):
        self.run("pg_ctl", "-D", self.dir(name), "-m", how, "stop")

    def promote(self, name):
        self.run("pg_ctl", "-D", self.dir(name), "-w", "promote")

    def connect(self, name):
        return psycopg.connect(f"host=127.0.0.1 port={self.port[name]} user=postgres dbname=postgres", autocommit=True)

    def close(self):
        for name in self.port:
            try:
                self.stop(name, "immediate")
            except RuntimeError:
                pass                               # it was not running
        shutil.rmtree(self.home, ignore_errors=True)

def one(db, sql, *args):
    return db.execute(sql, args).fetchone()[0]

def wait_for(db, lsn):
    while not one(db, "SELECT pg_last_wal_replay_lsn() >= %s::pg_lsn", lsn):
        time.sleep(0.01)

if __name__ == "__main__":
    c = Cluster(["delhi", "mumbai"])
    try:
        c.primary("delhi")
        delhi = c.connect("delhi")
        delhi.execute("CREATE TABLE stock (item text PRIMARY KEY, pieces int)")
        delhi.execute("INSERT INTO stock VALUES ('rice', 40)")
        c.standby("mumbai", "delhi")
        mumbai = c.connect("mumbai")
        print("in Mumbai:", mumbai.execute("SELECT * FROM stock").fetchall(), " came with the copy")

        delhi.execute("INSERT INTO stock VALUES ('salt', 15)")
        delhi.execute("UPDATE stock SET pieces = 39 WHERE item = 'rice'")
        lsn = one(delhi, "SELECT pg_current_wal_lsn()")
        wait_for(mumbai, lsn)
        print("in Mumbai:", mumbai.execute("SELECT * FROM stock ORDER BY item").fetchall(), " came with the log")

        same = one(mumbai, "SELECT pg_last_wal_replay_lsn()") == lsn
        print("both have reached the same place in the log:", same)
        try:
            mumbai.execute("UPDATE stock SET pieces = 38 WHERE item = 'rice'")
        except psycopg.Error as e:
            print("a write in Mumbai:", e)
        row = delhi.execute("SELECT application_name, state, sync_state FROM pg_stat_replication").fetchone()
        print("Delhi knows its copies:", row)
    finally:
        c.close()
