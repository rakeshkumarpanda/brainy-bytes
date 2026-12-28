//@note The database does the work, and Java compares two positions of the write ahead log. The type of a position is pg_lsn, which JDBC hands over as text.
// The same 280,000 rows with keys that grow, and with random keys. We compare the size of the index and the log.
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;

public class Main {
    record Fill(String table, String sql) {}

    static final Fill[] FILL = {
        new Fill("growing", "INSERT INTO growing SELECT n, 'x' FROM generate_series(%d, %d) n"),
        // multiplying by a large odd number scatters the keys over the whole range and repeats none of them
        //@ Scattered keys without repetition. A real UUID would be twice as long and would make the difference larger.
        new Fill("random", "INSERT INTO random SELECT (n * 2654435761) %% 4294967296, 'x' FROM generate_series(%d, %d) n"),
    };

    static String one(Statement db, String sql) throws SQLException {
        try (var rows = db.executeQuery(sql)) {
            rows.next();
            return rows.getString(1);
        }
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var connection = DriverManager.getConnection(url); var db = connection.createStatement()) {
            //@ A small addition that comes with Postgres and looks into the pages of an index.
            db.execute("CREATE EXTENSION pgstattuple");                   // reports how full the pages of an index are
            db.execute("CREATE TABLE growing (id bigint PRIMARY KEY, note text)");
            db.execute("CREATE TABLE random  (id bigint PRIMARY KEY, note text)");
            for (Fill fill : FILL) {
                long log = 0;
                //@ We play a server that runs for a long time and makes a checkpoint now and then.
                db.execute("CHECKPOINT");
                for (int part = 0; part < 14; part++) {                   // fourteen portions of 20,000 rows
                    //@ The position in the write ahead log. The difference between two positions is the amount written.
                    String before = one(db, "SELECT pg_current_wal_insert_lsn()");
                    db.execute(fill.sql().formatted(part * 20000 + 1, part * 20000 + 20000));
                    log += Long.parseLong(one(db, "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), '" + before + "')"));
                    db.execute("CHECKPOINT");
                }
                //@ How many leaf pages there are and how full they are.
                try (var index = db.executeQuery("SELECT leaf_pages, avg_leaf_density FROM pgstatindex('" + fill.table() + "_pkey')")) {
                    index.next();
                    System.out.printf("%-8s keys: index has %,5d leaf pages, %.0f%% full, log written %5.0f MB%n",
                            fill.table(), index.getLong(1), index.getDouble(2), log / 1e6);
                }
            }
        }
    }
}
