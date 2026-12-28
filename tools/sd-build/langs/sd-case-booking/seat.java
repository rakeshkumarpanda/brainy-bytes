//@note Each person is a thread with a JDBC connection of its own. A CyclicBarrier holds the threads back until all fifty stand ready, and then lets them go together.
// Fifty people press Buy for the last seat in the same moment. Four ways to sell it, on a real Postgres.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");

    interface Way {
        boolean buy(Connection con) throws Exception;
    }

    record Seat(String state, int version) {}

    static Seat look(Connection con, String sql) throws SQLException {
        try (var s = con.createStatement(); var row = s.executeQuery(sql)) {
            row.next();
            return new Seat(row.getString("state"), row.getInt("version"));
        }
    }

    static int run(Connection con, String sql, int... values) throws SQLException {
        try (var s = con.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) s.setInt(i + 1, values[i]);
            return s.executeUpdate();
        }
    }

    static boolean hope(Connection con) throws Exception {         // look, think, write
        var seat = look(con, "SELECT * FROM seat WHERE id = 1");
        //@ The dangerous walk between looking and writing.
        Thread.sleep(20);                                          // checking the name, the price, the age
        if (!seat.state().equals("free")) return false;
        run(con, "UPDATE seat SET state = 'sold' WHERE id = 1");
        return true;
    }

    static boolean lock(Connection con) throws Exception {         // pessimistic: hold the row while thinking
        //@ FOR UPDATE takes the row. The next one waits here until we are done.
        var seat = look(con, "SELECT * FROM seat WHERE id = 1 FOR UPDATE");
        Thread.sleep(20);
        if (!seat.state().equals("free")) return false;
        run(con, "UPDATE seat SET state = 'sold' WHERE id = 1");
        return true;
    }

    static boolean version(Connection con) throws Exception {      // optimistic: think freely, check when writing
        var seen = look(con, "SELECT * FROM seat WHERE id = 1");
        Thread.sleep(20);
        if (!seen.state().equals("free")) return false;
        //@ The change happens only if the version is still the one we saw.
        return run(con, "UPDATE seat SET state = 'sold', version = version + 1 WHERE id = 1 AND version = ?", seen.version()) == 1;
    }

    static boolean oneStatement(Connection con) throws Exception { // think first, then one change with a condition
        Thread.sleep(20);
        //@ The condition is a part of the change, so nobody can come in between.
        return run(con, "UPDATE seat SET state = 'sold' WHERE id = 1 AND state = 'free'") == 1;
    }

    static void rush(Connection db, String name, Way way) throws Exception {
        run(db, "TRUNCATE seat, ticket");
        run(db, "INSERT INTO seat VALUES (1, 'free', 1)");
        var ready = new CyclicBarrier(51);
        long start;
        List<Future<?>> people = new ArrayList<>();
        try (var pool = Executors.newFixedThreadPool(50)) {
            for (int i = 0; i < 50; i++) {
                int n = i;
                people.add(pool.submit(() -> {
                    try (var con = DriverManager.getConnection(URL)) {
                        con.setAutoCommit(false);
                        ready.await();
                        if (way.buy(con)) run(con, "INSERT INTO ticket VALUES (1, ?)", n);
                        con.commit();
                        return null;
                    }
                }));
            }
            ready.await();
            start = System.nanoTime();
            for (var person : people) person.get();
        }
        double took = (System.nanoTime() - start) / 1e9;
        try (var s = db.createStatement(); var row = s.executeQuery("SELECT count(*) FROM ticket")) {
            row.next();
            System.out.printf("%-14s tickets sold for one seat: %2d   all 50 have an answer after %s than half a second%n", name, row.getInt(1), took > 0.5 ? "more" : "less");
        }
    }

    public static void main(String[] args) throws Exception {
        try (var db = DriverManager.getConnection(URL)) {
            run(db, "CREATE TABLE seat (id int PRIMARY KEY, state text NOT NULL, version int NOT NULL)");
            run(db, "CREATE TABLE ticket (seat int NOT NULL, buyer int NOT NULL)");
            rush(db, "hope", Main::hope);
            rush(db, "lock", Main::lock);
            rush(db, "version", Main::version);
            rush(db, "oneStatement", Main::oneStatement);

            run(db, "TRUNCATE ticket");
            //@ A rule in the table itself. It holds even if the code above it is wrong.
            run(db, "ALTER TABLE ticket ADD UNIQUE (seat)");       // the last net below all of them
            run(db, "INSERT INTO ticket VALUES (1, 7)");
            try {
                run(db, "INSERT INTO ticket VALUES (1, 8)");
            } catch (SQLException e) {
                if (!"23505".equals(e.getSQLState())) throw e;     // 23505 is the code of a unique violation
                System.out.println("second ticket for seat 1: " + e.getMessage().lines().findFirst().orElse(""));
            }
        }
    }
}
