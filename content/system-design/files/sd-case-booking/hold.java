// 8.6 Design ticket booking and flash sales
// Program "hold" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" hold.java (Java 21 or newer).

// A seat is held for some minutes while the buyer pays. We move our own clock, the database is a real Postgres.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;

public class Main {
    static Connection db;

    static void run(String sql) throws SQLException {
        try (var s = db.createStatement()) {
            s.executeUpdate(sql);
        }
    }

    /** Changes all these seats or none of them, and says which of the two happened. */
    static boolean allOrNone(List<String> seats, String sql, Object... values) throws SQLException {
        db.setAutoCommit(false);
        try (var change = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) change.setObject(i + 1, values[i]);
            boolean all = change.executeUpdate() == seats.size();
            if (all) db.commit();
            else db.rollback();                                // one seat was gone, so give the others back
            return all;
        } finally {
            db.setAutoCommit(true);
        }
    }

    /** All seats or none. A hold that has run out counts as free, nobody has to clean up first. */
    static boolean hold(String who, List<String> seats, int now) throws SQLException {
        int seconds = 600;
        return allOrNone(seats, """
                WITH mine AS (SELECT id FROM seat WHERE id = ANY(?)
                              AND (state = 'free' OR (state = 'held' AND until <= ?)) ORDER BY id FOR UPDATE)
                UPDATE seat SET state = 'held', holder = ?, until = ? FROM mine WHERE seat.id = mine.id""",
                seats.toArray(new String[0]), now, who, now + seconds);
    }

    /** The money has arrived. The seats are sold only if they still belong to this buyer. */
    static boolean pay(String who, List<String> seats, int now) throws SQLException {
        return allOrNone(seats, """
                UPDATE seat SET state = 'sold', until = NULL
                WHERE id = ANY(?) AND holder = ? AND state = 'held' AND until > ?""", seats.toArray(new String[0]), who, now);
    }

    static void show(int now, String what, boolean answer) throws SQLException {
        List<String> all = new ArrayList<>();
        try (var s = db.createStatement(); var row = s.executeQuery("SELECT id, state, holder, until FROM seat ORDER BY id")) {
            while (row.next()) {
                String state = row.getString("state");
                if (state.equals("held")) state = row.getInt("until") > now ? "held by " + row.getString("holder") : "run out";
                all.add(row.getString("id") + ":" + state);
            }
        }
        System.out.printf("%4d s  %-28s %-3s   %s%n", now, what, answer ? "yes" : "no", String.join(" ", all));
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        run("""
                CREATE TABLE seat (id text PRIMARY KEY, state text NOT NULL DEFAULT 'free',
                                   holder text, until int, CHECK (state = 'free' OR holder IS NOT NULL))""");
        run("INSERT INTO seat (id) SELECT 'A' || n FROM generate_series(1, 5) n");

        show(0, "Asha holds A1 A2", hold("Asha", List.of("A1", "A2"), 0));
        show(60, "Bela wants A2 A3", hold("Bela", List.of("A2", "A3"), 60));
        show(90, "Bela holds A3 A4", hold("Bela", List.of("A3", "A4"), 90));
        show(300, "Asha pays", pay("Asha", List.of("A1", "A2"), 300));
        show(700, "Chen holds A3, Bela is late", hold("Chen", List.of("A3"), 700));
        show(705, "Bela's money arrives", pay("Bela", List.of("A3", "A4"), 705));
        db.close();
    }
}
