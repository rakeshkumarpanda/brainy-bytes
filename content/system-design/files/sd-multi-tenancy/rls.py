# 6.5 Multi-tenancy: many customers on one system
# Program "rls.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Row level security on a real Postgres: the database adds the condition on the tenant by itself.
import os

import psycopg

admin = psycopg.connect(os.environ["SD_PG_DSN"], autocommit=True)
admin.execute("""
    CREATE ROLE rls_owner; CREATE ROLE rls_app; GRANT CREATE ON SCHEMA public TO rls_owner;
    SET ROLE rls_owner;
    CREATE FUNCTION me() RETURNS int STABLE LANGUAGE sql AS $$ SELECT NULLIF(current_setting('app.tenant', true), '')::int $$;
    CREATE TABLE invoice (tenant_id int NOT NULL DEFAULT me(), id int NOT NULL, sum int, PRIMARY KEY (tenant_id, id));
    CREATE TABLE coupon  (code text PRIMARY KEY, tenant_id int NOT NULL DEFAULT me());
    INSERT INTO invoice VALUES (1, 1, 40), (1, 2, 70), (2, 1, 900);
    INSERT INTO coupon VALUES ('SUMMER', 2);
    ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
    ALTER TABLE coupon  ENABLE ROW LEVEL SECURITY;
    CREATE POLICY own ON invoice USING (tenant_id = me()) WITH CHECK (tenant_id = me());
    CREATE POLICY own ON coupon  USING (tenant_id = me()) WITH CHECK (tenant_id = me());
    GRANT SELECT, INSERT, UPDATE, DELETE ON invoice, coupon TO rls_app;
    RESET ROLE;
""")


def ask(role, tenant, sql):
    with admin.transaction(), admin.cursor() as c:              # one transaction is one request
        c.execute(f"SET LOCAL ROLE {role}")
        if tenant:
            c.execute("SELECT set_config('app.tenant', %s, true)", (str(tenant),))    # true: only for this transaction
        try:
            with admin.transaction():
                c.execute(sql)
                return c.fetchall() if c.description else f"{c.rowcount} rows changed"
        except psycopg.Error as e:
            return "ERROR " + str(e).split("\n")[0]


ALL = "SELECT tenant_id, id, sum FROM invoice ORDER BY 1, 2"
print("tenant 1 asks for everything:", ask("rls_app", 1, ALL))
print("tenant 2 asks for everything:", ask("rls_app", 2, ALL))
print("no tenant set:               ", ask("rls_app", None, ALL))
print("1 changes invoices of 2:     ", ask("rls_app", 1, "UPDATE invoice SET sum = 0 WHERE tenant_id = 2"))
print("1 writes a row for 2:        ", ask("rls_app", 1, "INSERT INTO invoice VALUES (2, 9, 5)"))
print("1 writes without a tenant:   ", ask("rls_app", 1, "INSERT INTO invoice (id, sum) VALUES (3, 5) RETURNING tenant_id, id"))
print("1 takes a coupon name of 2:  ", ask("rls_app", 1, "INSERT INTO coupon (code) VALUES ('SUMMER')"))
print("the owner of the table:      ", len(ask("rls_owner", 1, ALL)), "rows")
admin.execute("ALTER TABLE invoice FORCE ROW LEVEL SECURITY")
print("the owner after FORCE:       ", len(ask("rls_owner", 1, ALL)), "rows")
print("a superuser:                 ", len(ask("postgres", 1, ALL)), "rows")
admin.execute("CREATE VIEW report AS SELECT * FROM invoice; GRANT SELECT ON report TO rls_app")
print("a view made by a superuser:  ", len(ask("rls_app", 1, "SELECT * FROM report")), "rows")
admin.execute("ALTER VIEW report SET (security_invoker = true)")
print("the view with the rights of the caller:", len(ask("rls_app", 1, "SELECT * FROM report")), "rows")
admin.execute("DROP OWNED BY rls_owner, rls_app CASCADE; DROP ROLE rls_owner, rls_app")
