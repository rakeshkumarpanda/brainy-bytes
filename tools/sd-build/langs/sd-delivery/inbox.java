//@note JDBC commits every statement by itself at first. After setAutoCommit(false) the statements belong to one transaction until commit.
// The same event arrives more than once and in the wrong order. A stock program with and without an inbox.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;

public class Main {
    record Event(String id, String item, int pieces) {}

    interface Handler {
        void handle(Event event) throws SQLException;
    }

    static Connection db;

    /** Runs one statement and says how many rows it changed. */
    static int execute(String sql, Object... values) throws SQLException {
        try (var statement = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) statement.setObject(i + 1, values[i]);
            return statement.executeUpdate();
        }
    }

    static List<Object> column(String sql) throws SQLException {
        List<Object> values = new ArrayList<>();
        try (var statement = db.createStatement(); var row = statement.executeQuery(sql)) {
            while (row.next()) values.add(row.getObject(1));
        }
        return values;
    }

    static void soldNaive(Event event) throws SQLException {
        execute("UPDATE stock SET pieces = pieces - ? WHERE item = ?", event.pieces(), event.item());
    }

    static void sold(Event event) throws SQLException {
        //@ The number in the book and the change in the stock belong together.
        db.setAutoCommit(false);
        try {
            //@ If the id is there, no row is inserted and the count is 0.
            int isNew = execute("INSERT INTO inbox VALUES (?) ON CONFLICT DO NOTHING", event.id());
            //@ Only the first delivery does the work.
            if (isNew == 1) soldNaive(event);
            db.commit();
        } catch (SQLException e) {
            db.rollback();
            throw e;
        } finally {
            db.setAutoCommit(true);
        }
    }

    static void deliver(String name, Handler handler, List<Event> arrived) throws SQLException {
        execute("DELETE FROM stock");
        execute("INSERT INTO stock VALUES ('tea', 20)");
        for (Event event : arrived) handler.handle(event);
        Object left = column("SELECT pieces FROM stock").getFirst();
        System.out.printf("%-11s %d deliveries of 3 events, 20 pieces became %s%n", name, arrived.size(), left);
    }

    /** Says whether the price was taken. */
    static boolean newPrice(String item, int rupees, int version) throws SQLException {
        //@ Take the change only if it is newer than what we have.
        return execute("""
            INSERT INTO price VALUES (?, ?, ?)
            ON CONFLICT (item) DO UPDATE SET rupees = excluded.rupees, version = excluded.version
            WHERE price.version < excluded.version""", item, rupees, version) == 1;
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        execute("CREATE TABLE stock (item text PRIMARY KEY, pieces int)");
        //@ One row for each event that was handled.
        execute("CREATE TABLE inbox (event_id text PRIMARY KEY, done_at timestamptz DEFAULT now())");
        //@ The version of the last change that was taken.
        execute("CREATE TABLE price (item text PRIMARY KEY, rupees int, version int)");

        List<Event> arrived = List.of(new Event("e1", "tea", 2), new Event("e2", "tea", 1),
            new Event("e2", "tea", 1),                                    // the relay crashed after sending
            new Event("e1", "tea", 2), new Event("e2", "tea", 1),         // our own restart
            new Event("e3", "tea", 4));
        deliver("soldNaive", Main::soldNaive, arrived);
        deliver("sold", Main::sold, arrived);
        System.out.println("in the inbox: " + column("SELECT event_id FROM inbox ORDER BY event_id"));

        for (int[] p : new int[][] {{40, 1}, {45, 3}, {42, 2}, {45, 3}}) {
            boolean taken = newPrice("tea", p[0], p[1]);
            System.out.printf("price %d, version %d: %s%n", p[0], p[1], taken ? "taken" : "ignored, it is not newer");
        }
        System.out.println("price of tea: " + column("SELECT rupees FROM price").getFirst());
        db.close();
    }
}
