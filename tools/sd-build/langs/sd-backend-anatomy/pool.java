//@note The pool is a blocking queue with the open connections. In a real project the package HikariCP does this work. The 60 requests are virtual threads, so the waiting costs almost nothing.
//@varies The exact times differ a little from run to run. Each request takes one or two thousandths of a second longer than in Python, so the greedy pool of 2 needs 3.1 seconds.
// What a connection costs, and what the size of a pool really decides. On a real Postgres.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.LinkedBlockingDeque;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");

    interface Task { void run() throws Exception; }
    interface Work { void on(Connection conn) throws Exception; }
    interface Job { void with(Pool pool) throws Exception; }

    static class Pool implements AutoCloseable {
        private final LinkedBlockingDeque<Connection> free = new LinkedBlockingDeque<>();

        Pool(int size) throws SQLException {
            for (int i = 0; i < size; i++) free.push(DriverManager.getConnection(URL));
        }

        void run(Work work) throws Exception {
            //@ Whoever finds the shelf empty waits here. Without a limit it would wait for ever.
            Connection conn = free.poll(5, TimeUnit.SECONDS);     // stand in line, but not for ever
            if (conn == null) throw new TimeoutException("no connection was free");
            try {
                work.on(conn);
            //@ The connection must go back, whatever happened. A connection that never returns is called a leak.
            } finally {
                free.push(conn);                                  // give it back, also after an error
            }
        }

        @Override public void close() throws SQLException {
            for (Connection conn : free) conn.close();
        }
    }

    static void execute(Connection conn, String sql) throws SQLException {
        try (var statement = conn.createStatement()) { statement.execute(sql); }
    }

    static double measure(Task task) throws Exception {
        long start = System.nanoTime();
        for (int i = 0; i < 100; i++) task.run();
        return (System.nanoTime() - start) / 1e9;
    }

    static void selectOverNew() throws SQLException {
        try (Connection conn = DriverManager.getConnection(URL)) { execute(conn, "SELECT 1"); }
    }

    /** 60 requests arrive together. How long until the last one is done? */
    static double crowd(int size, Job job) throws Exception {
        try (Pool pool = new Pool(size)) {
            long start = System.nanoTime();
            try (var people = Executors.newVirtualThreadPerTaskExecutor()) {
                List<Future<?>> requests = new ArrayList<>();
                for (int i = 0; i < 60; i++) requests.add(people.submit(() -> { job.with(pool); return null; }));
                for (Future<?> request : requests) request.get();
            }
            return (System.nanoTime() - start) / 1e9;
        }
    }

    static void query(Connection conn) throws SQLException {
        execute(conn, "SELECT pg_sleep(0.02)");                   // a query of 20 ms
    }

    static void tidy(Pool pool) throws Exception {
        //@ Tidy: the query, then the connection goes back.
        pool.run(Main::query);
        //@ The slow talk happens without a connection.
        Thread.sleep(80);                                         // talk to another service, without a connection
    }

    static void greedy(Pool pool) throws Exception {
        //@ Greedy: query and talk both happen while the connection is held.
        pool.run(conn -> {
            query(conn);
            Thread.sleep(80);                                     // the same talk, with the connection in the hand
        });
    }

    public static void main(String[] args) throws Exception {
        try (Pool pool = new Pool(1)) {
            Task overKept = () -> pool.run(conn -> execute(conn, "SELECT 1"));
            measure(overKept);                              // the first rounds are slow in Java, so they do not count
            measure(Main::selectOverNew);
            double fresh = measure(Main::selectOverNew);
            double kept = measure(overKept);
            System.out.println("100 queries, each with a new connection, are more than 10 times slower: " + (fresh > 10 * kept));
        }
        for (int size : new int[] {2, 6, 20}) {
            System.out.printf("pool of %2d: tidy %.1f s, greedy %.1f s%n", size, crowd(size, Main::tidy), crowd(size, Main::greedy));
        }
    }
}
