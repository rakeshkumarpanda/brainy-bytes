// 4.2 Time, order and unique ids
// Program "uuids" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" uuids.java (Java 21 or newer).

// The same 200,000 rows with a random key and with a key that begins with the time.
import java.io.IOException;
import java.io.StringReader;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.ThreadLocalRandom;
import org.postgresql.PGConnection;

public class Main {
    static final int ROWS = 200_000;

    // RFC 9562: 48 bits of time, 4 bits version, 12 random bits, 2 bits variant, 62 random bits.
    static UUID v7(long ms) {
        var random = ThreadLocalRandom.current();
        long first = ms << 16 | 7 << 12 | random.nextInt(1 << 12);
        long second = 2L << 62 | random.nextLong(1L << 62);
        return new UUID(first, second);
    }

    static String one(Statement db, String sql) throws SQLException {
        try (var row = db.executeQuery(sql)) {
            row.next();
            return row.getString(1);
        }
    }

    public static void main(String[] args) throws SQLException, IOException {
        System.out.println("example v4: " + UUID.randomUUID());
        System.out.println("example v7: " + v7(1_765_000_000_000L) + " and one second later " + v7(1_765_000_001_000L).toString().substring(0, 13) + "...");
        System.out.println();
        System.out.println("key    index   rows per page   pages touched by the last 1,000 rows   log written");
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var connection = DriverManager.getConnection(url); Statement db = connection.createStatement()) {
            var copy = connection.unwrap(PGConnection.class).getCopyAPI();
            for (String name : List.of("v4", "v7")) {
                db.execute("CREATE TABLE " + name + " (id uuid PRIMARY KEY, n int)");
                String start = one(db, "SELECT pg_current_wal_lsn()");
                for (int part = 0; part < ROWS; part += 1000) {
                    var lines = new StringBuilder();
                    for (int n = part; n < part + 1000; n++) {
                        UUID id = name.equals("v4") ? UUID.randomUUID() : v7(1_765_000_000_000L + n);
                        lines.append(id).append('\t').append(n).append('\n');
                    }
                    copy.copyIn("COPY " + name + " FROM STDIN", new StringReader(lines.toString()));
                }
                double log = Double.parseDouble(one(db, "SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), '" + start + "')"));
                long size = Long.parseLong(one(db, "SELECT pg_relation_size('" + name + "_pkey')"));
                db.execute("CREATE EXTENSION IF NOT EXISTS pageinspect");
                long pages = size / 8192;
                String touched = one(db, """
                    WITH leaf AS (SELECT p, (bt_page_stats('%1$s_pkey', p)).type AS t FROM generate_series(1, %2$d) p)
                    SELECT count(DISTINCT p) FROM leaf, LATERAL bt_page_items('%1$s_pkey', p) i
                    WHERE t = 'l' AND i.htid IN (SELECT ctid FROM %1$s WHERE n >= %3$d)""".formatted(name, pages - 1, ROWS - 1000));
                System.out.printf("%s   %5.1f MB  %10.0f   %17s of %4d   %18.0f MB%n", name, size / 1e6, (double) ROWS / pages, touched, pages, log / 1e6);
            }
        }
    }
}
