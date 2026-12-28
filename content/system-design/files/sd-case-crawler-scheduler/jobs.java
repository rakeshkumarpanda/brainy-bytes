// 8.9 Design a web crawler and a job scheduler
// Program "jobs" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" jobs.java (Java 21 or newer).

// An alarm clock for many machines: two schedulers, workers that borrow a job, and one worker that wakes up too late.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.stream.IntStream;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final int LEASE = 60;

    record Loan(long id, String job, int token) {}

    /** A scheduler writes down that this job is due. The key is the job and the planned time. */
    static int plan(Connection con, String job, int planned) throws SQLException {
        try (var insert = con.prepareStatement("INSERT INTO run (job, planned) VALUES (?, ?) ON CONFLICT DO NOTHING")) {
            insert.setString(1, job);
            insert.setInt(2, planned);
            return insert.executeUpdate();
        }
    }

    /** A worker borrows the oldest run that is due and that nobody holds. Rows locked by others are skipped. */
    static Loan take(Connection con, int now) throws SQLException {
        try (var borrow = con.prepareStatement("""
                UPDATE run SET state = 'running', until = ?, token = token + 1 WHERE id = (
                    SELECT id FROM run WHERE planned <= ? AND (state = 'waiting' OR (state = 'running' AND until <= ?))
                    ORDER BY planned, id LIMIT 1 FOR UPDATE SKIP LOCKED)
                RETURNING id, job, token""")) {
            borrow.setInt(1, now + LEASE);
            borrow.setInt(2, now);
            borrow.setInt(3, now);
            try (var row = borrow.executeQuery()) {
                return row.next() ? new Loan(row.getLong("id"), row.getString("job"), row.getInt("token")) : null;
            }
        }
    }

    /** The result counts only if the run still carries the number that this worker got. */
    static int finish(Connection con, Loan loan, String result) throws SQLException {
        try (var done = con.prepareStatement("UPDATE run SET state = 'done', result = ? WHERE id = ? AND token = ? AND state = 'running'")) {
            done.setString(1, result);
            done.setLong(2, loan.id());
            done.setInt(3, loan.token());
            return done.executeUpdate();
        }
    }

    static List<Long> work() throws SQLException {
        List<Long> got = new ArrayList<>();
        try (Connection con = DriverManager.getConnection(URL)) {
            for (Loan loan = take(con, 100); loan != null; loan = take(con, 100)) {
                if (finish(con, loan, "ok") != 1) throw new IllegalStateException("somebody else has this run");
                got.add(loan.id());
            }
        }
        return got;
    }

    public static void main(String[] args) throws Exception {
        try (Connection db = DriverManager.getConnection(URL); var sql = db.createStatement()) {
            sql.execute("""
                    CREATE TABLE run (id bigserial PRIMARY KEY, job text NOT NULL, planned int NOT NULL,
                                      state text NOT NULL DEFAULT 'waiting', until int NOT NULL DEFAULT 0,
                                      token int NOT NULL DEFAULT 0, result text, UNIQUE (job, planned))""");
            System.out.println("two schedulers plan the invoice run of minute 0: " + plan(db, "invoices", 0) + " and " + plan(db, "invoices", 0) + " row");
            Loan a = take(db, 5);
            System.out.println("  5 s  worker A borrows " + a.job() + " with number " + a.token() + " until second 65, and then stands still");
            System.out.println(" 30 s  worker B looks for work: " + take(db, 30));
            Loan b = take(db, 70);
            System.out.println(" 70 s  worker B borrows " + b.job() + " with number " + b.token());
            System.out.println(" 90 s  worker B finishes:  " + finish(db, b, "sent by B") + " row changed");
            System.out.println(" 95 s  worker A wakes up:  " + finish(db, a, "sent by A") + " rows changed");
            try (var row = sql.executeQuery("SELECT state, result FROM run")) {
                row.next();
                System.out.println("       the run says: (" + row.getString("state") + ", " + row.getString("result") + ")");
            }

            for (int n = 0; n < 400; n++) plan(db, "report " + n, 100);
            List<Long> got = new ArrayList<>();
            try (var crew = Executors.newFixedThreadPool(8)) {
                List<Future<List<Long>>> results = IntStream.range(0, 8).mapToObj(i -> crew.submit(Main::work)).toList();
                for (var result : results) got.addAll(result.get());
            }
            try (var row = sql.executeQuery("SELECT count(*) FROM run WHERE state <> 'done'")) {
                row.next();
                System.out.println("eight workers, 400 runs due at once: done " + got.size() + "   done twice " + (got.size() - new HashSet<>(got).size())
                        + "   still waiting " + row.getInt(1));
            }
        }
    }
}
