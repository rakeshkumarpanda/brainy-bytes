//@note The answer of pg has a list of fields, and it is empty when a command gives no rows. The program opens and ends each transaction itself.
// Row level security on a real Postgres: the database adds the condition on the tenant by itself.
import pg from "pg";

const admin = new pg.Client({ connectionString: process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres" });
await admin.connect();
await admin.query(`
  CREATE ROLE rls_owner; CREATE ROLE rls_app; GRANT CREATE ON SCHEMA public TO rls_owner;
  SET ROLE rls_owner;
  //@ The word true means: no error if the setting does not exist. After a transaction it can be an empty text, so NULLIF turns that into NULL.
  CREATE FUNCTION me() RETURNS int STABLE LANGUAGE sql AS $$ SELECT NULLIF(current_setting('app.tenant', true), '')::int $$;
  //@ New rows get the tenant of the request by themselves.
  CREATE TABLE invoice (tenant_id int NOT NULL DEFAULT me(), id int NOT NULL, sum int, PRIMARY KEY (tenant_id, id));
  CREATE TABLE coupon  (code text PRIMARY KEY, tenant_id int NOT NULL DEFAULT me());
  INSERT INTO invoice VALUES (1, 1, 40), (1, 2, 70), (2, 1, 900);
  INSERT INTO coupon VALUES ('SUMMER', 2);
  ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
  ALTER TABLE coupon  ENABLE ROW LEVEL SECURITY;
  //@ USING for what you see, WITH CHECK for what you write.
  CREATE POLICY own ON invoice USING (tenant_id = me()) WITH CHECK (tenant_id = me());
  CREATE POLICY own ON coupon  USING (tenant_id = me()) WITH CHECK (tenant_id = me());
  GRANT SELECT, INSERT, UPDATE, DELETE ON invoice, coupon TO rls_app;
  RESET ROLE;
`);

async function ask(role: string, tenant: number | null, sql: string): Promise<unknown[][] | string> {
  await admin.query("BEGIN");                                   // one transaction is one request
  try {
    //@ The application never works as a superuser and never as the owner.
    await admin.query(`SET LOCAL ROLE ${role}`);
    //@ The glasses for this one transaction.
    if (tenant) await admin.query("SELECT set_config('app.tenant', $1, true)", [String(tenant)]);   // true: only for this transaction
    const answer = await admin.query({ text: sql, rowMode: "array" });
    await admin.query("COMMIT");
    return answer.fields.length > 0 ? answer.rows : `${answer.rowCount} rows changed`;
  } catch (error) {
    await admin.query("ROLLBACK");
    if (error instanceof pg.DatabaseError) return "ERROR " + error.message;
    throw error;
  }
}

const ALL = "SELECT tenant_id, id, sum FROM invoice ORDER BY 1, 2";
console.log("tenant 1 asks for everything:", await ask("rls_app", 1, ALL));
console.log("tenant 2 asks for everything:", await ask("rls_app", 2, ALL));
console.log("no tenant set:               ", await ask("rls_app", null, ALL));
console.log("1 changes invoices of 2:     ", await ask("rls_app", 1, "UPDATE invoice SET sum = 0 WHERE tenant_id = 2"));
console.log("1 writes a row for 2:        ", await ask("rls_app", 1, "INSERT INTO invoice VALUES (2, 9, 5)"));
console.log("1 writes without a tenant:   ", await ask("rls_app", 1, "INSERT INTO invoice (id, sum) VALUES (3, 5) RETURNING tenant_id, id"));
console.log("1 takes a coupon name of 2:  ", await ask("rls_app", 1, "INSERT INTO coupon (code) VALUES ('SUMMER')"));
console.log("the owner of the table:      ", (await ask("rls_owner", 1, ALL)).length, "rows");
//@ Now the policy also counts for the owner of the table.
await admin.query("ALTER TABLE invoice FORCE ROW LEVEL SECURITY");
console.log("the owner after FORCE:       ", (await ask("rls_owner", 1, ALL)).length, "rows");
console.log("a superuser:                 ", (await ask("postgres", 1, ALL)).length, "rows");
await admin.query("CREATE VIEW report AS SELECT * FROM invoice; GRANT SELECT ON report TO rls_app");
console.log("a view made by a superuser:  ", (await ask("rls_app", 1, "SELECT * FROM report")).length, "rows");
//@ The view uses the rights of the one who asks and not of the one who made it.
await admin.query("ALTER VIEW report SET (security_invoker = true)");
console.log("the view with the rights of the caller:", (await ask("rls_app", 1, "SELECT * FROM report")).length, "rows");
await admin.query("DROP OWNED BY rls_owner, rls_app CASCADE; DROP ROLE rls_owner, rls_app");
await admin.end();
