// 1.5 The design interview method
// Program "schema" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" schema.java (Java 21 or newer).

// The scan table of the parcel service in a real Postgres: a good key, a poor key, and the same scan sent twice.
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;

public class Main {
    static final String QUESTION = "SELECT scanned_at, place, status FROM scan WHERE parcel_id = 777 ORDER BY scanned_at DESC";

    static void look(Statement db, String label) throws SQLException {
        try (ResultSet row = db.executeQuery("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + QUESTION)) {
            row.next();
            JsonObject top = JsonParser.parseString(row.getString(1)).getAsJsonArray().get(0).getAsJsonObject().getAsJsonObject("Plan");
            int pages = top.get("Shared Hit Blocks").getAsInt() + top.get("Shared Read Blocks").getAsInt();
            System.out.printf("%-28s %d rows found, %,5d pages of 8 kB read%n", label, top.get("Actual Rows").getAsInt(), pages);
        }
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (Connection connection = DriverManager.getConnection(url); Statement db = connection.createStatement()) {
            db.execute("DROP TABLE IF EXISTS scan");
            db.execute("""
                    CREATE TABLE scan (
                        parcel_id  bigint      NOT NULL,
                        scanned_at timestamptz NOT NULL,
                        event_id   bigint      NOT NULL,
                        place      text        NOT NULL,
                        status     text        NOT NULL
                    )""");
            db.execute("""
                    INSERT INTO scan
                    SELECT p, timestamptz '2026-12-01 08:00+00' + n * interval '3 hours', p * 100 + n, 'depot ' || n, 'moved'
                    FROM generate_series(1, 12) n, generate_series(1, 20000) p""");
            db.execute("ANALYZE scan");

            try (ResultSet row = db.executeQuery("SELECT count(*) FROM scan")) {
                row.next();
                System.out.printf("rows in the table: %,d%n", row.getLong(1));
            }
            look(db, "no key");
            db.execute("ALTER TABLE scan ADD PRIMARY KEY (event_id)");
            look(db, "key on event_id");
            db.execute("ALTER TABLE scan DROP CONSTRAINT scan_pkey");
            db.execute("ALTER TABLE scan ADD PRIMARY KEY (parcel_id, scanned_at, event_id)");
            look(db, "key starts with parcel_id");

            for (int attempt = 1; attempt <= 2; attempt++) {
                int added = db.executeUpdate("""
                        INSERT INTO scan VALUES (777, '2026-12-03 09:00+00', 77799, 'depot 13', 'delivered')
                        ON CONFLICT DO NOTHING""");
                System.out.printf("attempt %d to store event 77799: %d row added%n", attempt, added);
            }
        }
    }
}
