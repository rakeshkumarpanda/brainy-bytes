// 7.4 Changing data while the system runs
// Program "locks" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" locks.java (Java 21 or newer).

// A change that takes a millisecond, a slow report, and everybody who comes after them.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.Collections;
import java.util.Queue;
import java.util.concurrent.Callable;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static Connection main;

    static Connection connect() throws SQLException {
        return DriverManager.getConnection(URL);
    }

    static void execute(Connection db, String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    static Void report(int seconds) throws SQLException, InterruptedException {   // somebody reads in a long transaction
        try (var db = connect()) {
            db.setAutoCommit(false);
            execute(db, "SELECT sum(rupees) FROM account");
            Thread.sleep(seconds * 1000L);                            // and still holds its harmless lock
            db.commit();
        }
        return null;
    }

    static Void ask(Queue<Double> waits) throws SQLException {        // one short question on a connection of its own
        try (var db = connect()) {
            long start = System.nanoTime();
            execute(db, "SELECT rupees FROM account WHERE id = 7");
            waits.add((System.nanoTime() - start) / 1e6);
        }
        return null;
    }

    /** Returns the number of tries. patience is the longest time in ms that we stand in the queue. */
    static int change(String column, int patience) throws SQLException, InterruptedException {
        execute(main, "SET lock_timeout = " + patience);
        for (int tries = 1; ; tries++) {
            try {
                execute(main, "ALTER TABLE account ADD COLUMN " + column + " text");
                return tries;
            } catch (SQLException e) {
                if (!"55P03".equals(e.getSQLState())) throw e;
                Thread.sleep(300);                                    // step out of the queue and let the others pass
            }
        }
    }

    static Void queue() throws SQLException {
        String sql = """
                SELECT mode, granted, count(*) FROM pg_locks
                WHERE relation = 'account'::regclass GROUP BY 1, 2 ORDER BY 2 DESC, 1""";
        try (var db = connect(); var statement = db.createStatement(); var row = statement.executeQuery(sql)) {
            while (row.next()) {
                System.out.printf("      %-20s %s %s%n", row.getString(1),
                        row.getBoolean(2) ? "holds it" : "waits   ", row.getInt(3) == 1 ? "1" : "many");
            }
        }
        return null;
    }

    static void scene(String title, String column, int busy, int patience, boolean look) throws Exception {
        var waits = new ConcurrentLinkedQueue<Double>();
        int tries;
        double took;
        try (var people = Executors.newVirtualThreadPerTaskExecutor();          // close() waits for all of them
             var clock = Executors.newSingleThreadScheduledExecutor()) {
            Callable<Void> customer = () -> ask(waits);
            var door = clock.scheduleAtFixedRate(() -> people.submit(customer), 0, 20, TimeUnit.MILLISECONDS);
            if (busy > 0) people.submit(() -> report(busy));
            Thread.sleep(400);
            if (look) clock.schedule(Main::queue, 800, TimeUnit.MILLISECONDS);
            long start = System.nanoTime();
            tries = change(column, patience);
            took = (System.nanoTime() - start) / 1e9;
            Thread.sleep(200);
            door.cancel(false);
        }
        long slow = waits.stream().filter(w -> w > 100).count();
        System.out.printf("%s: change took %4.1f s in %d tries, longest customer %,5.0f ms, waited over 0.1 s: %d%n",
                title, took, tries, Collections.max(waits), slow);
    }

    public static void main(String[] args) throws Exception {
        main = connect();
        execute(main, "CREATE TABLE account (id int PRIMARY KEY, rupees int)");
        execute(main, "INSERT INTO account SELECT n, 100 FROM generate_series(1, 1000) n");
        for (int i = 0; i < 50; i++) ask(new ConcurrentLinkedQueue<>());        // warm up, the first calls of Java are slow
        scene("quiet table           ", "a", 0, 0, false);
        scene("behind a report of 2 s", "b", 2, 0, true);
        scene("patience of 50 ms     ", "c", 2, 50, false);
        main.close();
    }
}
