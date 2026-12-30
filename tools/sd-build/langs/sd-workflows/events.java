//@note The state is a record, and every event makes a new one. The two workers are threads, and a CyclicBarrier lets both of them read before anybody writes.
// An account that is stored as the list of what happened to it.
import com.google.gson.Gson;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

public class Main {
    record Account(int rupees) {}
    record Loaded(Account state, int version) {}
    record Event(int version, String type, Account data) {}

    static final String DSN = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final Gson JSON = new Gson();
    static final CyclicBarrier barrier = new CyclicBarrier(2);

    /** The only place that knows what an event means. */
    //@ All knowledge about the meaning of events is here.
    static Account apply(Account state, Event event) {
        return switch (event.type()) {
            case "Opened", "PaidIn" -> new Account(state.rupees() + event.data().rupees());
            case "PaidOut" -> new Account(state.rupees() - event.data().rupees());
            //@ Old programs must survive new kinds of events.
            default -> state;                                    // a type we do not know changes nothing
        };
    }

    static List<Event> events(Connection conn, String stream, int after) throws SQLException {
        List<Event> events = new ArrayList<>();
        try (var find = conn.prepareStatement("SELECT version, type, data FROM event WHERE stream = ? AND version > ? ORDER BY version")) {
            find.setString(1, stream);
            find.setInt(2, after);
            try (var row = find.executeQuery()) {
                while (row.next()) events.add(new Event(row.getInt(1), row.getString(2), JSON.fromJson(row.getString(3), Account.class)));
            }
        }
        return events;
    }

    static Loaded load(Connection conn, String stream, boolean useSnapshot) throws SQLException {
        var state = new Account(0);
        int version = 0;
        try (var find = conn.prepareStatement("SELECT version, state FROM snapshot WHERE stream = ?")) {
            find.setString(1, stream);
            try (var row = find.executeQuery()) {
                if (useSnapshot && row.next()) {
                    //@ Begin at the snapshot in place of an empty state.
                    version = row.getInt(1);
                    state = JSON.fromJson(row.getString(2), Account.class);
                }
            }
        }
        for (Event event : events(conn, stream, version)) {
            state = apply(state, event);
            version = event.version();
        }
        return new Loaded(state, version);
    }

    static void append(Connection conn, String stream, int expected, String type, int rupees) throws SQLException {
        try (var insert = conn.prepareStatement("INSERT INTO event (stream, version, type, data) VALUES (?, ?, ?, ?::jsonb)")) {
            insert.setString(1, stream);
            //@ I have seen everything up to expected, so mine is the next number.
            insert.setInt(2, expected + 1);
            insert.setString(3, type);
            insert.setString(4, JSON.toJson(new Account(rupees)));
            insert.executeUpdate();
        }
    }

    /** Load, decide, write. If somebody else was quicker, begin again. */
    static String payOut(int rupees) throws Exception {
        try (Connection conn = DriverManager.getConnection(DSN)) {
            for (int attempt = 1; ; attempt++) {
                Loaded now = load(conn, "acc-1", true);
                //@ For the demonstration both read before anybody writes.
                if (attempt == 1) barrier.await();               // both have read the same state
                if (now.state().rupees() < rupees) return "refused at try " + attempt + ", only " + now.state().rupees() + " left";
                try {
                    append(conn, "acc-1", now.version(), "PaidOut", rupees);
                    return "paid at try " + attempt;
                } catch (SQLException e) {
                    //@ Somebody else wrote this number. Load again and decide again.
                    if (!"23505".equals(e.getSQLState())) throw e;   // 23505: the version is taken
                }
            }
        }
    }

    static void execute(Connection db, String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    public static void main(String[] args) throws Exception {
        Connection db = DriverManager.getConnection(DSN);
        //@ Only one event can be number 4 of an account.
        execute(db, """
            CREATE TABLE event (nr bigint GENERATED ALWAYS AS IDENTITY, stream text, version int, type text, data jsonb,
            PRIMARY KEY (stream, version))""");
        execute(db, "CREATE TABLE snapshot (stream text PRIMARY KEY, version int, state jsonb)");

        append(db, "acc-1", 0, "Opened", 1000);
        append(db, "acc-1", 1, "PaidIn", 500);
        append(db, "acc-1", 2, "PaidOut", 300);
        System.out.println("now: " + load(db, "acc-1", true));

        List<String> notes = new ArrayList<>();
        try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<String>> two = List.of(pool.submit(() -> payOut(700)), pool.submit(() -> payOut(700)));
            for (var one : two) notes.add(one.get());
        }
        Collections.sort(notes);
        System.out.println("two want 700 at once: " + notes);
        System.out.println("now: " + load(db, "acc-1", true));
        var past = new Account(0);
        for (Event event : events(db, "acc-1", 0)) {
            System.out.println("   " + event.version() + " " + event.type() + " " + event.data().rupees());
            //@ Play only the first two events.
            if (event.version() <= 2) past = apply(past, event);
        }
        System.out.println("after event 2 it was: " + past);

        //@ A second account with 50,000 events.
        execute(db, """
            INSERT INTO event (stream, version, type, data)
            SELECT 'acc-2', n, CASE WHEN n = 1 THEN 'Opened' ELSE 'PaidIn' END, '{"rupees": 1}' FROM generate_series(1, 50000) n""");
        long start = System.nanoTime();
        Loaded all = load(db, "acc-2", false);
        long slow = System.nanoTime() - start;
        try (var save = db.prepareStatement("INSERT INTO snapshot VALUES ('acc-2', ?, ?::jsonb)")) {
            save.setInt(1, all.version());
            save.setString(2, JSON.toJson(all.state()));
            save.executeUpdate();
        }
        append(db, "acc-2", all.version(), "PaidIn", 5);
        start = System.nanoTime();
        Loaded more = load(db, "acc-2", true);
        long quick = System.nanoTime() - start;
        System.out.printf("50,000 events: %d rupees, with a snapshot one event more: %d at version %d%n",
            all.state().rupees(), more.state().rupees(), more.version());
        System.out.println("the snapshot is more than 10 times quicker: " + (slow > 10 * quick));
        db.close();
    }
}
