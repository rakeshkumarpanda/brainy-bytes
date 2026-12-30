// 3.1 Database basics for design
// Program "two_at_once" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" two_at_once.java (Java 21 or newer).

// Two people buy the last concert seats at the same moment. Four ways to write the same purchase.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import org.postgresql.util.PSQLException;

public class Main {
    interface Meeting {
        void meet() throws Exception;
    }

    interface Style {
        void buy(Connection c, Meeting meeting) throws Exception;
    }

    record Version(String label, Style style, int isolation) {}

    static final String JDBC = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");

    static int seats(Connection c, String sql) throws SQLException {
        try (Statement s = c.createStatement(); ResultSet rows = s.executeQuery(sql)) {
            rows.next();
            return rows.getInt(1);
        }
    }

    static void setSeats(Connection c, int seats) throws SQLException {
        try (PreparedStatement change = c.prepareStatement("UPDATE show SET seats = ? WHERE id = 1")) {
            change.setInt(1, seats);
            change.executeUpdate();
        }
    }

    static void readThenWrite(Connection c, Meeting meeting) throws Exception {
        int seats = seats(c, "SELECT seats FROM show WHERE id = 1");
        meeting.meet();                                     // both have read the same number now
        setSeats(c, seats - 1);
    }

    static void lockFirst(Connection c, Meeting meeting) throws Exception {
        meeting.meet();
        int seats = seats(c, "SELECT seats FROM show WHERE id = 1 FOR UPDATE");
        setSeats(c, seats - 1);
    }

    static void oneStatement(Connection c, Meeting meeting) throws Exception {
        meeting.meet();
        try (Statement s = c.createStatement()) {
            s.executeUpdate("UPDATE show SET seats = seats - 1 WHERE id = 1");
        }
    }

    /** Buys one seat and returns a note when the database refused the first try. */
    static String buy(Version version, CyclicBarrier barrier) throws Exception {
        String note = "";
        try (Connection c = DriverManager.getConnection(JDBC)) {
            c.setAutoCommit(false);
            c.setTransactionIsolation(version.isolation());
            for (int attempt = 1; attempt <= 3; attempt++) {
                boolean first = attempt == 1;               // only the first try waits for the other buyer
                try {
                    version.style().buy(c, () -> {
                        if (first) barrier.await(10, TimeUnit.SECONDS);
                    });
                    c.commit();
                    return note;
                } catch (PSQLException e) {
                    c.rollback();
                    if (!"40001".equals(e.getSQLState())) throw e;
                    note = e.getSQLState() + " " + e.getServerErrorMessage().getMessage() + ", so it tries again";
                }
            }
        }
        return note + ", and gives up";
    }

    public static void main(String[] args) throws Exception {
        List<Version> versions = List.of(
                new Version("read, then write", Main::readThenWrite, Connection.TRANSACTION_READ_COMMITTED),
                new Version("read with FOR UPDATE", Main::lockFirst, Connection.TRANSACTION_READ_COMMITTED),
                new Version("one UPDATE statement", Main::oneStatement, Connection.TRANSACTION_READ_COMMITTED),
                new Version("read, then write, REPEATABLE READ", Main::readThenWrite, Connection.TRANSACTION_REPEATABLE_READ));
        try (Connection db = DriverManager.getConnection(JDBC); Statement setup = db.createStatement();
                var buyers = Executors.newFixedThreadPool(2)) {
            setup.execute("CREATE TABLE show (id integer PRIMARY KEY, seats integer NOT NULL)");
            setup.execute("INSERT INTO show VALUES (1, 10)");
            for (Version version : versions) {
                setSeats(db, 10);
                CyclicBarrier barrier = new CyclicBarrier(2);
                Callable<String> buyer = () -> buy(version, barrier);
                var both = buyers.invokeAll(List.of(buyer, buyer));      // waits until both have finished
                int left = seats(db, "SELECT seats FROM show WHERE id = 1");
                System.out.printf("%-35s 2 sold, %d left   %s%n", version.label(), left, left == 8 ? "correct" : "ONE SALE WAS LOST");
                for (var one : both) {
                    if (!one.get().isEmpty()) System.out.println("    one buyer got " + one.get());
                }
            }
        }
    }
}
