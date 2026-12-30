//@note JDBC begins a transaction with setAutoCommit(false), and commit or rollback ends it. The number that executeUpdate returns is 0 when the event was known before.
// Notifications on a real Postgres: a repeated event, a bundle of likes, and a worker that dies at the worst moment.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.LinkedHashMap;
import java.util.Map;

public class Main {
    static Connection db;

    static final Map<String, String> screen = new LinkedHashMap<>();        // what the phone shows: one line for each collapse id
    static int sounds = 0;

    static void createTables() throws SQLException {
        try (var s = db.createStatement()) {
            s.execute("CREATE TABLE seen (event_id text PRIMARY KEY)");
            s.execute("""
                    CREATE TABLE notice (
                        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                        user_id text, topic text, people int, last_who text, state text DEFAULT 'waiting')""");
            //@ For each person and topic there can be only one bundle that is still waiting.
            s.execute("CREATE UNIQUE INDEX one_open_bundle ON notice (user_id, topic) WHERE state = 'waiting'");
        }
    }

    static boolean firstTime(String eventId) throws SQLException {
        //@ The inbox pattern: an event id can be written down only once.
        try (var s = db.prepareStatement("INSERT INTO seen VALUES (?) ON CONFLICT DO NOTHING")) {
            s.setString(1, eventId);
            return s.executeUpdate() == 1;
        }
    }

    static int bundle(String user, String topic, String who) throws SQLException {
        //@ If a bundle waits already, make it larger instead of adding a new one.
        try (var s = db.prepareStatement("""
                INSERT INTO notice (user_id, topic, people, last_who) VALUES (?, ?, 1, ?)
                ON CONFLICT (user_id, topic) WHERE state = 'waiting'
                DO UPDATE SET people = notice.people + 1, last_who = excluded.last_who
                RETURNING people""")) {
            s.setString(1, user);
            s.setString(2, topic);
            s.setString(3, who);
            var row = s.executeQuery();
            row.next();
            return row.getInt("people");
        }
    }

    static void event(String eventId, String user, String topic, String who) throws SQLException {
        db.setAutoCommit(false);                                            // both rows or none
        try {
            if (firstTime(eventId)) {
                System.out.println("  " + eventId + " " + who + " likes " + topic + ": the bundle holds " + bundle(user, topic, who));
            } else {
                System.out.println("  " + eventId + " known already, nothing to do");
            }
            db.commit();
        } catch (SQLException e) {
            db.rollback();
            throw e;
        } finally {
            db.setAutoCommit(true);
        }
    }

    static void pushService(String collapseId, String text) {
        sounds++;
        //@ The phone replaces an older line that has the same collapse id.
        screen.put(collapseId, text);
    }

    static void worker(String name, boolean dies) throws SQLException {
        //@ Several workers can take work without waiting for each other.
        String take = "SELECT id, user_id, topic, people, last_who FROM notice WHERE state = 'waiting' ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED";
        try (var look = db.prepareStatement(take); var done = db.prepareStatement("UPDATE notice SET state = 'sent' WHERE id = ?")) {
            var row = look.executeQuery();
            if (!row.next()) {
                System.out.println("  " + name + ": nothing waits");
                return;
            }
            String topic = row.getString("topic"), who = row.getString("last_who");
            int people = row.getInt("people");
            String text = people == 1 ? who + " likes " + topic : who + " and " + (people - 1) + " others like " + topic;
            pushService(row.getString("user_id") + "/" + topic, text);
            System.out.println("  " + name + " sent: " + text);
            if (dies) {
                System.out.println("  " + name + " dies before it can write that down");
                return;
            }
            done.setLong(1, row.getLong("id"));
            done.executeUpdate();
        }
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        createTables();
        System.out.println("events arrive");
        event("e1", "ben", "your photo", "asha");
        event("e2", "ben", "your photo", "carl");
        event("e2", "ben", "your photo", "carl");
        event("e3", "ben", "your photo", "dev");
        System.out.println("the workers");
        worker("worker 1", true);
        worker("worker 2", false);
        worker("worker 2", false);
        System.out.println("the phone of Ben made " + sounds + " sounds and shows " + screen.values());
        db.close();
    }
}
