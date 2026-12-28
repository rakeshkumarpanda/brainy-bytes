# 7.8 Security and privacy architecture
# Program "rotate.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Changing a database login while three copies of a service keep working. The two logins share the same rights.
import os
import psycopg

DSN = os.environ["SD_PG_DSN"]
admin = psycopg.connect(DSN, autocommit=True)
admin.execute("CREATE TABLE orders (id int); INSERT INTO orders VALUES (1), (2)")
admin.execute("CREATE ROLE shop_rights NOLOGIN; GRANT SELECT ON orders TO shop_rights")
for name in ("shop_a", "shop_b"):
    admin.execute(f"CREATE ROLE {name} NOLOGIN IN ROLE shop_rights")

def login_allowed(name, yes):
    admin.execute(f"ALTER ROLE {name} {'LOGIN' if yes else 'NOLOGIN'}")

class Copy:
    def __init__(self, store):
        self.store = store
        self.reload()
    def reload(self):
        self.user = self.store["user"]                       # read the secret again
    def work(self):
        try:
            with psycopg.connect(DSN.replace("user=postgres", f"user={self.user}")) as c:
                return c.execute("SELECT count(*) FROM orders").fetchone()[0] == 2
        except psycopg.OperationalError:
            return False

def change(overlap):
    login_allowed("shop_a", True); login_allowed("shop_b", False)
    store = {"user": "shop_a"}
    copies = [Copy(store) for _ in range(3)]
    failed = 0
    login_allowed("shop_b", True)                            # 1. the new login works
    store["user"] = "shop_b"                                 # 2. the store hands it out
    if not overlap:
        login_allowed("shop_a", False)
    for copy in copies:                                      # 3. the copies notice one after another
        failed += sum(not c.work() for c in copies)
        copy.reload()
    if overlap:
        login_allowed("shop_a", False)                       # 4. only now the old login ends
    failed += sum(not c.work() for c in copies)
    return failed

print("old login ends at once:      failed requests:", change(False), "of 12")
print("old login ends when unused:  failed requests:", change(True), "of 12")

login_allowed("shop_a", True)
old = psycopg.connect(DSN.replace("user=postgres", "user=shop_a"), autocommit=True)
login_allowed("shop_a", False)
print("a connection that was open before still reads:", old.execute("SELECT count(*) FROM orders").fetchone()[0], "orders")
ended = admin.execute("SELECT count(pg_terminate_backend(pid, 5000)) FROM pg_stat_activity WHERE usename = 'shop_a'").fetchone()[0]
print("connections ended by the administrator:", ended)
try:
    old.execute("SELECT 1")
    print("the old connection still works")
except psycopg.OperationalError:
    print("now the old connection is closed, too")
admin.execute("DROP OWNED BY shop_rights; DROP ROLE shop_a, shop_b, shop_rights")
