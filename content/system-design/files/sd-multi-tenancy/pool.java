// 6.5 Multi-tenancy: many customers on one system
// Program "pool" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" pool.java (Java 21 or newer).

// A connection is used by one request after another. What does the second one find there?
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final String COUNT = "SELECT count(*), min(tenant_id) FROM invoice";

    static void run(Connection c, String sql) throws SQLException {
        try (var s = c.createStatement()) {
            s.execute(sql);
        }
    }

    static String count(Connection c) throws SQLException {
        try (var s = c.createStatement(); var rows = s.executeQuery(COUNT)) {
            rows.next();
            return "(" + rows.getInt(1) + ", " + rows.getObject(2) + ")";
        }
    }

    static void setTenant(Connection c, int tenant) throws SQLException {
        try (var s = c.prepareStatement("SELECT set_config('app.tenant', ?, true)")) {
            s.setString(1, String.valueOf(tenant));
            s.execute();
        }
    }

    static String careless(Connection shared, Integer tenant) throws SQLException {
        if (tenant != null) {                                   // a bug: some path forgets to set it
            run(shared, "SET app.tenant = '" + tenant + "'");   // stays until the connection is closed
        }
        return count(shared);
    }

    static String careful(Connection shared, Integer tenant) throws SQLException {
        shared.setAutoCommit(false);
        try {
            if (tenant != null) setTenant(shared, tenant);
            return count(shared);
        } finally {
            shared.rollback();                                  // the setting ends with the transaction
            shared.setAutoCommit(true);
        }
    }

    static String plan(Connection shared) throws SQLException {
        List<String> lines = new ArrayList<>();
        shared.setAutoCommit(false);
        setTenant(shared, 7);
        try (var s = shared.createStatement();
             var rows = s.executeQuery("EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF, BUFFERS) SELECT sum(sum) FROM invoice")) {
            while (rows.next()) lines.add(rows.getString(1));
        }
        shared.setAutoCommit(true);
        String buffers = lines.stream().filter(line -> line.contains("Buffers")).findFirst().orElseThrow();
        int pages = Pattern.compile("(?:hit|read)=(\\d+)").matcher(buffers).results().mapToInt(found -> Integer.parseInt(found.group(1))).sum();
        String scan = lines.stream().filter(line -> line.contains("Scan")).findFirst().orElseThrow();
        return scan.replace("->", "").split(" on | \\(")[0].strip() + " " + pages + " pages of 8 KB";
    }

    public static void main(String[] args) throws SQLException {
        try (Connection admin = DriverManager.getConnection(URL)) {
            run(admin, """
                CREATE ROLE pool_app;
                CREATE TABLE invoice (tenant_id int, id int, sum int);
                INSERT INTO invoice SELECT n % 500 + 1, n, n % 90 FROM generate_series(1, 200000) n;
                ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
                CREATE POLICY own ON invoice USING (tenant_id = NULLIF(current_setting('app.tenant', true), '')::int);
                GRANT SELECT ON invoice TO pool_app;
                ANALYZE invoice;
                """);
            try (Connection shared = DriverManager.getConnection(URL)) {        // the one connection of our small pool
                run(shared, "SET ROLE pool_app");
                System.out.println("careless, request of tenant 7:        " + careless(shared, 7));
                System.out.println("careless, next request forgets it:    " + careless(shared, null) + " <- rows of tenant 7");
                run(shared, "RESET app.tenant");
                System.out.println("careful, request of tenant 7:         " + careful(shared, 7));
                System.out.println("careful, next request forgets it:     " + careful(shared, null));

                System.out.println("without an index:                     " + plan(shared));
                run(admin, "CREATE INDEX ON invoice (tenant_id, id)");
                run(admin, "VACUUM ANALYZE invoice");
                System.out.println("with an index that begins with tenant: " + plan(shared));
            }
            run(admin, "DROP OWNED BY pool_app; DROP ROLE pool_app");
        }
    }
}
