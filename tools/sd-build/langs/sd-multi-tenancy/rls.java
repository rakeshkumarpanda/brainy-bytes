//@note The method execute says whether a command gives rows. The word true in set_config binds the tenant to the transaction, so autocommit is off while the program asks.
// Row level security on a real Postgres: the database adds the condition on the tenant by itself.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final String ALL = "SELECT tenant_id, id, sum FROM invoice ORDER BY 1, 2";
    static final String SETUP = """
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
            """;

    /** The rows of a query, or a text for every other command. */
    record Answer(List<List<Integer>> rows, String text) {
        @Override public String toString() { return rows == null ? text : rows.toString(); }
    }

    static void run(Connection c, String sql) throws SQLException {
        try (var s = c.createStatement()) {
            s.execute(sql);
        }
    }

    static Answer ask(Connection c, String role, Integer tenant, String sql) throws SQLException {
        c.setAutoCommit(false);                                 // one transaction is one request
        try (var s = c.createStatement()) {
            //@ The application never works as a superuser and never as the owner.
            s.execute("SET LOCAL ROLE " + role);
            if (tenant != null) {
                //@ The glasses for this one transaction.
                try (var set = c.prepareStatement("SELECT set_config('app.tenant', ?, true)")) {        // true: only for this transaction
                    set.setString(1, tenant.toString());
                    set.execute();
                }
            }
            if (!s.execute(sql)) return new Answer(null, s.getUpdateCount() + " rows changed");
            List<List<Integer>> rows = new ArrayList<>();
            var result = s.getResultSet();
            while (result.next()) {
                List<Integer> row = new ArrayList<>();
                for (int i = 1; i <= result.getMetaData().getColumnCount(); i++) row.add(result.getInt(i));
                rows.add(row);
            }
            return new Answer(rows, "");
        } catch (SQLException e) {
            c.rollback();
            return new Answer(null, e.getMessage().split("\n")[0].replace("ERROR:", "ERROR"));
        } finally {
            c.setAutoCommit(true);                              // this also ends the transaction
        }
    }

    public static void main(String[] args) throws SQLException {
        try (Connection admin = DriverManager.getConnection(URL)) {
            run(admin, SETUP);
            System.out.println("tenant 1 asks for everything: " + ask(admin, "rls_app", 1, ALL));
            System.out.println("tenant 2 asks for everything: " + ask(admin, "rls_app", 2, ALL));
            System.out.println("no tenant set:                " + ask(admin, "rls_app", null, ALL));
            System.out.println("1 changes invoices of 2:      " + ask(admin, "rls_app", 1, "UPDATE invoice SET sum = 0 WHERE tenant_id = 2"));
            System.out.println("1 writes a row for 2:         " + ask(admin, "rls_app", 1, "INSERT INTO invoice VALUES (2, 9, 5)"));
            System.out.println("1 writes without a tenant:    " + ask(admin, "rls_app", 1, "INSERT INTO invoice (id, sum) VALUES (3, 5) RETURNING tenant_id, id"));
            System.out.println("1 takes a coupon name of 2:   " + ask(admin, "rls_app", 1, "INSERT INTO coupon (code) VALUES ('SUMMER')"));
            System.out.println("the owner of the table:       " + ask(admin, "rls_owner", 1, ALL).rows().size() + " rows");
            //@ Now the policy also counts for the owner of the table.
            run(admin, "ALTER TABLE invoice FORCE ROW LEVEL SECURITY");
            System.out.println("the owner after FORCE:        " + ask(admin, "rls_owner", 1, ALL).rows().size() + " rows");
            System.out.println("a superuser:                  " + ask(admin, "postgres", 1, ALL).rows().size() + " rows");
            run(admin, "CREATE VIEW report AS SELECT * FROM invoice; GRANT SELECT ON report TO rls_app");
            System.out.println("a view made by a superuser:   " + ask(admin, "rls_app", 1, "SELECT * FROM report").rows().size() + " rows");
            //@ The view uses the rights of the one who asks and not of the one who made it.
            run(admin, "ALTER VIEW report SET (security_invoker = true)");
            System.out.println("the view with the rights of the caller: " + ask(admin, "rls_app", 1, "SELECT * FROM report").rows().size() + " rows");
            run(admin, "DROP OWNED BY rls_owner, rls_app CASCADE; DROP ROLE rls_owner, rls_app");
        }
    }
}
