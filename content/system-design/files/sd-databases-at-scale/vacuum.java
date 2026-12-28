// 3.7 Databases at scale
// Program "vacuum" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" vacuum.java (Java 21 or newer).

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static Connection db;

    static void execute(Connection c, String sql) throws SQLException {
        try (var statement = c.createStatement()) {
            statement.execute(sql);
        }
    }

    static void look(String what) throws SQLException {
        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT pg_relation_size('stock')")) {
            row.next();
            System.out.printf("%-52s %6.1f MB%n", what, row.getLong(1) / 1024 / 1024.0);
        }
    }

    static void changeAll() throws SQLException {
        execute(db, "UPDATE stock SET amount = amount + 1");
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(URL);
        execute(db, "CREATE TABLE stock (id int PRIMARY KEY, amount int, note text) WITH (autovacuum_enabled = off)");
        execute(db, "INSERT INTO stock SELECT i, 0, repeat('x', 80) FROM generate_series(1, 100000) i");

        look("100,000 rows");
        for (int i = 0; i < 3; i++) changeAll();
        look("every row changed three times, no vacuum");
        execute(db, "VACUUM stock");
        look("after VACUUM");
        for (int i = 0; i < 3; i++) {
            changeAll();
            execute(db, "VACUUM stock");
        }
        look("changed three times more, VACUUM after each round");

        // somebody opens a transaction, looks at something and goes to lunch
        try (Connection lunch = DriverManager.getConnection(URL)) {
            lunch.setAutoCommit(false);
            lunch.setTransactionIsolation(Connection.TRANSACTION_REPEATABLE_READ);
            execute(lunch, "SELECT 1");
            for (int i = 0; i < 5; i++) {
                changeAll();
                execute(db, "VACUUM stock");
            }
            look("five times more, with an open transaction elsewhere");
            String who = "SELECT state, now() - xact_start > interval '0' AS open FROM pg_stat_activity "
                    + "WHERE backend_xmin IS NOT NULL AND pid <> pg_backend_pid()";
            try (var statement = db.createStatement(); var row = statement.executeQuery(who)) {
                while (row.next()) System.out.println("who holds it back: " + row.getString("state") + ", open: " + row.getBoolean("open"));
            }
        }

        execute(db, "VACUUM stock");
        look("transaction closed, VACUUM again");
        execute(db, "VACUUM FULL stock");
        look("VACUUM FULL writes a new, dense file");
        db.close();
    }
}
