// 6.6 Anatomy of a production service
// Program "limits" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" limits.java (Java 21 or newer).

// Three limits that Postgres offers, tried on a real server.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");

    static Connection connect(boolean autoCommit) throws SQLException {
        Connection conn = DriverManager.getConnection(URL);
        conn.setAutoCommit(autoCommit);
        return conn;
    }

    static void execute(Connection conn, String sql) throws SQLException {
        try (var statement = conn.createStatement()) { statement.execute(sql); }
    }

    static void attempt(String name, Connection conn, String sql) throws SQLException {
        long start = System.nanoTime();
        String result = "done";
        try {
            execute(conn, sql);
        } catch (SQLException e) {
            result = e.getMessage().lines().findFirst().orElse("").replaceFirst("^(ERROR|FATAL): ", "");
            if (!conn.isClosed()) conn.rollback();
        }
        System.out.printf("%-22s %.1f s  %s%n", name, (System.nanoTime() - start) / 1e9, result);
    }

    public static void main(String[] args) throws SQLException, InterruptedException {
        try (Connection setup = connect(true); Connection app = connect(false); Connection forgetful = connect(false)) {
            execute(setup, "CREATE TABLE seat (id int PRIMARY KEY, guest text)");
            execute(setup, "INSERT INTO seat VALUES (1, NULL), (2, NULL)");

            execute(app, "SET statement_timeout = '300ms'");
            app.commit();
            attempt("a slow query", app, "SELECT pg_sleep(10)");

            // This one opens a transaction and never ends it.
            execute(forgetful, "SET idle_in_transaction_session_timeout = '1s'");
            forgetful.commit();
            execute(forgetful, "UPDATE seat SET guest = 'Asha' WHERE id = 1");

            execute(app, "SET statement_timeout = '5s'");
            execute(app, "SET lock_timeout = '200ms'");
            app.commit();
            attempt("a row that is locked", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1");
            attempt("another row", app, "UPDATE seat SET guest = 'Ben' WHERE id = 2");
            app.commit();

            Thread.sleep(1200);                                   // Postgres loses patience with the forgetful one
            attempt("the forgetful session", forgetful, "SELECT 1");
            attempt("the row, once more", app, "UPDATE seat SET guest = 'Ben' WHERE id = 1");
            app.commit();
            try (var row = setup.createStatement().executeQuery("SELECT guest FROM seat WHERE id = 1")) {
                row.next();
                System.out.println("seat 1 belongs to " + row.getString(1));
            }
        }
    }
}
