//@note Every worker is a normal thread with a connection of its own, because a JDBC connection can serve only one transaction at a time.
//@varies The times and the numbers of repetitions depend on the computer and on chance, so they are others in every run. The conclusion is the same.
// What does strictness cost? Eight workers move people on and off call, with and without a net.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.atomic.AtomicBoolean;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final int WARDS = 40, WORKERS = 8, ROUNDS = 250;        // 40 busy wards, two people in each

    static void run(Connection c, String sql) throws SQLException {
        try (var s = c.createStatement()) {
            s.execute(sql);
        }
    }

    static void change(Connection c, int ward, int person) throws SQLException {
        boolean[] onCall = new boolean[2];
        //@ The check reads both people of the ward.
        try (var s = c.prepareStatement("SELECT person, on_call FROM duty WHERE ward = ?")) {
            s.setInt(1, ward);
            try (var rows = s.executeQuery()) {
                while (rows.next()) onCall[rows.getInt(1)] = rows.getBoolean(2);
            }
        }
        boolean last = onCall[person] && !onCall[1 - person];
        if (!last) {                                       // the last one has to stay
            try (var s = c.prepareStatement("UPDATE duty SET on_call = ? WHERE ward = ? AND person = ?")) {
                s.setBoolean(1, !onCall[person]);
                s.setInt(2, ward);
                s.setInt(3, person);
                s.executeUpdate();
            }
        }
        c.commit();
    }

    /** Returns how often the database refused. */
    static int worker(String level, int apart, int seed) throws SQLException {
        Random random = new Random(seed);
        int again = 0;
        try (var c = DriverManager.getConnection(URL)) {
            run(c, "SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL " + level);
            c.setAutoCommit(false);
            for (int round = 0; round < ROUNDS; round++) {
                int ward = random.nextInt(WARDS) * apart, person = random.nextInt(2);
                boolean done = false;
                while (!done) {
                    try {
                        change(c, ward, person);
                        done = true;
                    } catch (SQLException e) {
                        if (!"40001".equals(e.getSQLState())) throw e;
                        c.rollback();
                        //@ Refused, so again from the beginning, with a new look.
                        again++;
                    }
                }
            }
        }
        return again;
    }

    static Set<Integer> watch(AtomicBoolean stop) throws SQLException {
        Set<Integer> empty = new HashSet<>();
        try (var c = DriverManager.getConnection(URL); var s = c.createStatement()) {
            while (!stop.get()) {
                //@ Finds the wards in which nobody is on call.
                try (var rows = s.executeQuery("SELECT ward FROM duty GROUP BY ward HAVING NOT bool_or(on_call)")) {
                    while (rows.next()) empty.add(rows.getInt(1));
                }
            }
        }
        return empty;
    }

    static void test(Connection db, String level, int apart) throws SQLException, InterruptedException, ExecutionException {
        run(db, "DROP TABLE IF EXISTS duty");
        run(db, "CREATE TABLE duty (ward int, person int, on_call boolean, PRIMARY KEY (ward, person))");
        run(db, "INSERT INTO duty SELECT w, p, true FROM generate_series(0, " + (WARDS * apart - 1) + ") w, generate_series(0, 1) p");
        run(db, "ANALYZE duty");
        try (var pool = Executors.newFixedThreadPool(WORKERS + 1)) {
            var stop = new AtomicBoolean();
            Future<Set<Integer>> guard = pool.submit(() -> watch(stop));
            long start = System.nanoTime();
            List<Future<Integer>> jobs = new ArrayList<>();
            for (int seed = 0; seed < WORKERS; seed++) {
                int s = seed;
                jobs.add(pool.submit(() -> worker(level, apart, s)));
            }
            int again = 0;
            for (var job : jobs) again += job.get();
            double took = (System.nanoTime() - start) / 1e9;
            stop.set(true);
            System.out.printf("%-15s %5d wards: %d changes in %4.1f s, tried again %4d times, wards seen empty: %d%n",
                    level, WARDS * apart, WORKERS * ROUNDS, took, again, guard.get().size());
        }
    }

    public static void main(String[] args) throws SQLException, InterruptedException, ExecutionException {
        try (var db = DriverManager.getConnection(URL)) {
            test(db, "REPEATABLE READ", 1);
            test(db, "SERIALIZABLE", 1);
            //@ The third run has a large table, in which the busy wards lie far apart.
            test(db, "SERIALIZABLE", 500);
        }
    }
}
