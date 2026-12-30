//@note Each worker is a virtual thread with its own connection. The method invokeAll starts all four and waits until they have ended. A connection with setAutoCommit(false) is always inside a transaction, and commit ends one and opens the next.
// A job queue in one Postgres table. Four workers take jobs at the same time, first with plain row locks,
// then with SKIP LOCKED. At the end a worker dies in the middle of a job.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");

    static Integer takeJob(Connection conn, String skip) throws SQLException {
        //@ The first ready row, locked for this worker. The skip part is added for the second run.
        String take = "SELECT id FROM job WHERE state = 'ready' ORDER BY id LIMIT 1 FOR UPDATE " + skip;
        try (var statement = conn.createStatement(); var row = statement.executeQuery(take)) {
            return row.next() ? row.getInt("id") : null;
        }
    }

    static Void worker(String skip, List<Integer> log) throws SQLException, InterruptedException {
        try (Connection conn = DriverManager.getConnection(URL)) {      // each worker has its own connection
            //@ From here on every job is one transaction, and the lock lives as long as this transaction.
            conn.setAutoCommit(false);
            while (true) {
                Integer id = takeJob(conn, skip);
                if (id == null) return null;
                Thread.sleep(50);                                       // the work itself
                run(conn, "UPDATE job SET state = 'done' WHERE id = " + id);
                //@ Work and state are saved together when the transaction ends.
                conn.commit();
                log.add(id);
            }
        }
    }

    static void run(Connection conn, String sql) throws SQLException {
        try (var statement = conn.createStatement()) {
            statement.execute(sql);
        }
    }

    static void shift(Connection db, String skip) throws SQLException, InterruptedException, ExecutionException {
        run(db, "TRUNCATE job");
        run(db, "INSERT INTO job SELECT n, 'send receipt ' || n FROM generate_series(1, 40) n");
        List<Integer> log = new CopyOnWriteArrayList<>();               // the number of each job that was done
        long start = System.nanoTime();
        try (var team = Executors.newVirtualThreadPerTaskExecutor()) {
            Callable<Void> worker = () -> worker(skip, log);
            for (var end : team.invokeAll(Collections.nCopies(4, worker))) end.get();      // an error in a worker comes out here
        }
        double took = (System.nanoTime() - start) / 1e9;
        int most = log.stream().mapToInt(id -> Collections.frequency(log, id)).max().orElse(0);
        System.out.printf("%-12s 40 jobs in %.1f s, most often done: %d time%n", skip.isEmpty() ? "plain lock" : skip, took, most);
    }

    public static void main(String[] args) throws SQLException, InterruptedException, ExecutionException {
        Connection db = DriverManager.getConnection(URL);
        run(db, "CREATE TABLE job (id int PRIMARY KEY, task text, state text DEFAULT 'ready')");
        shift(db, "");
        shift(db, "SKIP LOCKED");

        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT count(*) FROM job WHERE state = 'ready'")) {
            row.next();
            System.out.println("jobs left: " + row.getInt(1));
        }
        run(db, "INSERT INTO job VALUES (41, 'send receipt 41')");
        Connection dying = DriverManager.getConnection(URL);            // this worker takes job 41 and will crash
        //@ This worker never commits.
        dying.setAutoCommit(false);
        System.out.println("dying worker holds job " + takeJob(dying, "SKIP LOCKED"));
        System.out.println("another worker sees " + takeJob(db, "SKIP LOCKED"));
        //@ Postgres notices the broken connection and takes everything back.
        dying.close();                                                  // the connection breaks, no commit
        Thread.sleep(200);
        System.out.println("after the crash another worker sees job " + takeJob(db, "SKIP LOCKED"));
        db.close();
    }
}
