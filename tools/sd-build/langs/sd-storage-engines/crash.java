//@note The broken connection arrives as an exception of the driver. Every new connection is tried in a loop until the server answers again.
// A real crash. We kill one server process of Postgres in the middle of the work and look at what is left.
// Run this only on a database that you can throw away. It needs the superuser and Linux or macOS.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;

public class Main {
    static final String JDBC = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");

    static void run(Connection c, String sql) throws SQLException {
        try (var statement = c.createStatement()) {
            statement.execute(sql);
        }
    }

    static int number(Connection c, String sql) throws SQLException {
        try (var statement = c.createStatement(); var rows = statement.executeQuery(sql)) {
            rows.next();
            return rows.getInt(1);
        }
    }

    static Connection knockUntilOpen() throws SQLException, InterruptedException {
        for (int attempt = 1; ; attempt++) {                         // the server restarts and reads its log
            try {
                //@ We knock until the server has finished its recovery.
                return DriverManager.getConnection(JDBC);
            } catch (SQLException e) {
                if (attempt == 100) throw e;
                Thread.sleep(100);
            }
        }
    }

    public static void main(String[] args) throws SQLException, InterruptedException {
        Connection db = DriverManager.getConnection(JDBC);
        run(db, "CREATE TABLE orders (id integer)");
        //@ Faster to write, and without any protection.
        run(db, "CREATE UNLOGGED TABLE clicks (id integer)");        // unlogged: changes are not written to the WAL
        run(db, "CHECKPOINT");                                       // all pages are on disk now, both tables are empty

        //@ Runs in its own transaction and is committed at once.
        run(db, "INSERT INTO orders SELECT generate_series(1, 5000)");   // committed, but only the WAL knows it for certain
        run(db, "INSERT INTO clicks SELECT generate_series(1, 5000)");
        Connection unfinished = DriverManager.getConnection(JDBC);
        unfinished.setAutoCommit(false);
        //@ This transaction stays open when the crash comes.
        run(unfinished, "INSERT INTO orders SELECT generate_series(5001, 9000)");      // no commit
        System.out.println("before the crash: 5,000 orders and 5,000 clicks committed, 4,000 orders not committed");

        int victim = number(unfinished, "SELECT pg_backend_pid()");
        try {
            //@ A superuser may start a program on the server. Here it kills one of the processes.
            run(db, "COPY (SELECT 1) TO PROGRAM 'kill -9 " + victim + "'");    // the hardest way to stop a process
            Thread.sleep(1000);
            run(db, "SELECT 1");
        } catch (SQLException e) {
            System.out.println("our connection broke: " + e.getClass().getSimpleName());
        }

        try (Connection fresh = knockUntilOpen()) {
            System.out.printf("after recovery:   %,d orders, %,d clicks%n",
                    number(fresh, "SELECT count(*) FROM orders"), number(fresh, "SELECT count(*) FROM clicks"));
        }
    }
}
