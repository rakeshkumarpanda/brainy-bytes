// 3.7 Databases at scale
// Program "pool" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" pool.java (Java 21 or newer).

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");

    static Connection connect() throws SQLException {
        return DriverManager.getConnection(URL);
    }

    /** The first value of the first row. */
    static String first(Connection c, String sql) throws SQLException {
        try (var statement = c.createStatement(); var row = statement.executeQuery(sql)) {
            row.next();
            return row.getString(1);
        }
    }

    // 2. A pool. Ten connections that are lent out and given back.
    static class Pool implements AutoCloseable {
        final BlockingQueue<Connection> free;

        Pool(int size) throws SQLException {
            free = new ArrayBlockingQueue<>(size);
            for (int i = 0; i < size; i++) free.add(connect());
        }

        String run(String sql) throws SQLException, InterruptedException {
            Connection c = free.take();                 // waits here if all of them are lent out
            try {
                return first(c, sql);
            } finally {
                free.put(c);
            }
        }

        @Override
        public void close() throws SQLException {
            for (Connection c : free) c.close();
        }
    }

    static String fresh(String sql) throws SQLException {
        try (Connection c = connect()) {
            return first(c, sql);
        }
    }

    static double measure(Callable<String> work, int n) throws Exception {
        long began = System.nanoTime();
        for (int i = 0; i < n; i++) work.call();
        return (System.nanoTime() - began) / 1e6 / n;
    }

    public static void main(String[] args) throws Exception {
        // 1. How many can come in at all?
        List<Connection> guests = new ArrayList<>();
        String refused = null;
        while (refused == null) {
            try {
                guests.add(connect());
            } catch (SQLException e) {
                refused = e.getMessage().replace("FATAL: ", "");
            }
        }
        System.out.println(guests.size() + " connections were opened, the next one: " + refused);
        for (Connection guest : guests) guest.close();
        Thread.sleep(500);

        try (Pool pool = new Pool(10); Pool one = new Pool(1)) {
            double slow = measure(() -> fresh("SELECT 1"), 100), fast = measure(() -> pool.run("SELECT 1"), 100);
            System.out.println("SELECT 1 with a new connection takes at least 5 times as long as with one from the pool: " + (slow > 5 * fast));

            // 3. 400 clients at the same moment, ten connections
            List<Future<String>> answers = new ArrayList<>();
            try (var clients = Executors.newVirtualThreadPerTaskExecutor()) {
                for (int i = 0; i < 400; i++) answers.add(clients.submit(() -> pool.run("SELECT pg_backend_pid()")));
            }
            var processes = new HashSet<String>();
            for (var answer : answers) processes.add(answer.get());
            System.out.println(answers.size() + " clients were served by at most ten processes of Postgres: " + (processes.size() <= 10));

            // 4. What the next client finds in a shared connection
            System.out.println("client B before:             " + one.run("SHOW statement_timeout"));
            one.run("SELECT set_config('statement_timeout', '50ms', false)");       // client A changes the session
            System.out.println("client B after client A:     " + one.run("SHOW statement_timeout"));
            one.run("SELECT set_config('statement_timeout', '0', false)");
            one.run("SELECT set_config('statement_timeout', '50ms', true)");        // true: only for this transaction
            System.out.println("with a setting that is local: " + one.run("SHOW statement_timeout"));
        }
    }
}
