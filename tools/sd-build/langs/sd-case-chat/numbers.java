//@note Each phone is a thread with a JDBC connection of its own. An ExecutorService starts them, and closing it waits until all have finished. The AtomicIntegers count, because several threads add to them.
//@varies The random numbers of Java are others than those of Python, so another number of messages is sent twice. The conclusions are the same.
// Numbers for messages on a real Postgres: a global counter that hides a message, and a counter for each chat.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    record Sent(int n, boolean fresh) {}

    static final AtomicInteger messages = new AtomicInteger(), repeats = new AtomicInteger(), correct = new AtomicInteger();

    static Connection connect() throws SQLException {
        return DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
    }

    /** Runs a query with some values and gives the first row, or null if there is none. */
    static ResultSet first(Connection con, String sql, Object... values) throws SQLException {
        var s = con.prepareStatement(sql);
        s.closeOnCompletion();
        for (int i = 0; i < values.length; i++) s.setObject(i + 1, values[i]);
        var rows = s.executeQuery();
        if (rows.next()) return rows;
        rows.close();
        return null;
    }

    static void run(Connection con, String sql, Object... values) throws SQLException {
        try (var s = con.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) s.setObject(i + 1, values[i]);
            s.execute();
        }
    }

    static void hiddenMessage(Connection db) throws SQLException {
        System.out.println("one counter for everything");
        try (var a = connect(); var b = connect()) {
            a.setAutoCommit(false);
            b.setAutoCommit(false);
            String insert = "INSERT INTO simple (body) VALUES (?) RETURNING id";
            System.out.println("  A takes number " + first(a, insert, "from A").getInt(1) + " and is slow");
            System.out.println("  B takes number " + first(b, insert, "from B").getInt(1) + " and is fast");
            b.commit();
            //@ The phone remembers the largest number that it has seen.
            int seen = first(db, "SELECT max(id) FROM simple").getInt(1);
            System.out.println("  the phone loads everything and remembers " + seen);
            a.commit();
            List<String> news = new ArrayList<>();
            //@ And later it asks only for what is larger.
            try (var ask = db.prepareStatement("SELECT body FROM simple WHERE id > ?")) {
                ask.setInt(1, seen);
                for (var rows = ask.executeQuery(); rows.next(); ) news.add(rows.getString("body"));
            }
            int count = first(db, "SELECT count(*) FROM simple").getInt(1);
            System.out.println("  A is done. News after " + seen + " for the phone: " + news + " but the table holds " + count);
        }
    }

    static Sent send(Connection con, int chat, String clientId, String body) throws SQLException {
        con.setAutoCommit(false);
        try {
            //@ Whoever wants to write into this chat waits here for the one before him.
            int last = first(con, "SELECT last FROM chat WHERE id = ? FOR UPDATE", chat).getInt(1);     // wait for your turn
            var old = first(con, "SELECT n FROM message WHERE chat = ? AND client_id = ?", chat, clientId);
            //@ The id of the phone is known: give the old number back and write nothing.
            if (old != null) return new Sent(old.getInt(1), false);
            run(con, "INSERT INTO message VALUES (?, ?, ?, ?)", chat, last + 1, clientId, body);
            run(con, "UPDATE chat SET last = last + 1 WHERE id = ?", chat);
            return new Sent(last + 1, true);
        } finally {
            con.commit();                               // after an error this rolls back
        }
    }

    static Void phone(int number) throws SQLException {
        var random = new Random(number);
        try (var con = connect()) {
            for (int i = 0; i < 100; i++) {
                String key = "p" + number + "-" + i;
                int n = send(con, 1, key, "hello").n();
                messages.incrementAndGet();
                //@ Three of ten messages are sent a second time.
                if (random.nextDouble() < 0.3) {        // no answer, so once more
                    repeats.incrementAndGet();
                    if (send(con, 1, key, "hello").equals(new Sent(n, false))) correct.incrementAndGet();
                }
            }
        }
        return null;
    }

    public static void main(String[] args) throws Exception {
        try (var db = connect()) {
            //@ The usual automatic number, one counter for the whole table.
            run(db, "CREATE TABLE simple (id bigserial PRIMARY KEY, body text)");
            run(db, "CREATE TABLE chat (id int PRIMARY KEY, last int NOT NULL DEFAULT 0)");
            run(db, "CREATE TABLE message (chat int, n int, client_id text, body text, PRIMARY KEY (chat, n), UNIQUE (chat, client_id))");
            run(db, "INSERT INTO chat VALUES (1), (2)");
            hiddenMessage(db);

            System.out.println("\na counter for each chat, 8 phones write 100 messages each into chat 1");
            try (var phones = Executors.newFixedThreadPool(8)) {
                var work = new ArrayList<Future<Void>>();
                for (int i = 0; i < 8; i++) {
                    int number = i;
                    work.add(phones.submit(() -> phone(number)));
                }
                for (var one : work) one.get();         // an error of a phone would appear here
            }
            var stored = first(db, "SELECT count(*), min(n), max(n) FROM message WHERE chat = 1");
            System.out.println("  " + messages + " messages, " + repeats + " of them sent twice");
            System.out.printf("  stored: %d, numbers from %d to %d, so there is no hole and no double%n", stored.getInt(1), stored.getInt(2), stored.getInt(3));
            System.out.println("  every repetition got the old number back: " + (correct.get() == repeats.get()));
            System.out.println("  chat 2 was not touched, its last number is " + first(db, "SELECT last FROM chat WHERE id = 2").getInt(1));
        }
    }
}
