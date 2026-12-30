//@note The two buyers are two threads, each with its own connection, and a CyclicBarrier is the point where they meet.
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
        //@ The two buyers wait for each other here, so that the race happens every time.
        meeting.meet();                                     // both have read the same number now
        setSeats(c, seats - 1);
    }

    static void lockFirst(Connection c, Meeting meeting) throws Exception {
        meeting.meet();
        //@ FOR UPDATE locks the row until the transaction ends.
        int seats = seats(c, "SELECT seats FROM show WHERE id = 1 FOR UPDATE");
        setSeats(c, seats - 1);
    }

    static void oneStatement(Connection c, Meeting meeting) throws Exception {
        meeting.meet();
        try (Statement s = c.createStatement()) {
            //@ The database reads and writes in one step.
            s.executeUpdate("UPDATE show SET seats = seats - 1 WHERE id = 1");
        }
    }

    /** Buys one seat and returns a note when the database refused the first try. */
    static String buy(Version version, CyclicBarrier barrier) throws Exception {
        String note = "";
        try (Connection c = DriverManager.getConnection(JDBC)) {
            c.setAutoCommit(false);
            //@ The isolation level says how strictly this transaction is kept apart from others.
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
                    //@ A refused transaction is not a disaster. It is tried again from the start.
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
                //@ Each version starts with 10 seats and sells two of them.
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
