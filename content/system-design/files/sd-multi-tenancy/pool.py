# 6.5 Multi-tenancy: many customers on one system
# Program "pool.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A connection is used by one request after another. What does the second one find there?
import os

import psycopg

admin = psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True)
admin.execute("""
    CREATE ROLE pool_app;
    CREATE TABLE invoice (tenant_id int, id int, sum int);
    INSERT INTO invoice SELECT n % 500 + 1, n, n % 90 FROM generate_series(1, 200000) n;
    ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
    CREATE POLICY own ON invoice USING (tenant_id = NULLIF(current_setting('app.tenant', true), '')::int);
    GRANT SELECT ON invoice TO pool_app;
    ANALYZE invoice;
""")
shared = psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True)      # the one connection of our small pool
shared.execute("SET ROLE pool_app")
COUNT = "SELECT count(*), min(tenant_id) FROM invoice"


def careless(tenant):
    if tenant:                                                          # a bug: some path forgets to set it
        shared.execute(f"SET app.tenant = '{int(tenant)}'")             # stays until the connection is closed
    return shared.execute(COUNT).fetchone()


def careful(tenant):
    with shared.transaction():
        if tenant:
            shared.execute("SELECT set_config('app.tenant', %s, true)", (str(tenant),))
        return shared.execute(COUNT).fetchone()                         # the setting ends with the transaction


print("careless, request of tenant 7:       ", careless(7))
print("careless, next request forgets it:   ", careless(None), "<- rows of tenant 7")
shared.execute("RESET app.tenant")
print("careful, request of tenant 7:        ", careful(7))
print("careful, next request forgets it:    ", careful(None))


def plan():
    with shared.transaction():
        shared.execute("SELECT set_config('app.tenant', '7', true)")
        lines = [r[0] for r in shared.execute("EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF, BUFFERS) SELECT sum(sum) FROM invoice")]
    pages = next(l for l in lines if "Buffers" in l).split(":")[1].replace("shared", "").split()
    scan = next(l for l in lines if "Scan" in l).replace("->", "").split(" on ")[0].split(" (")[0].strip()
    return scan, sum(int(p.split("=")[1]) for p in pages if p.startswith(("hit", "read"))), "pages of 8 KB"


print("without an index:                    ", *plan())
admin.execute("CREATE INDEX ON invoice (tenant_id, id)")
admin.execute("VACUUM ANALYZE invoice")
print("with an index that begins with tenant:", *plan())
shared.close()
admin.execute("DROP OWNED BY pool_app; DROP ROLE pool_app")
