//@note Gson turns the card into JSON and back. It leaves a field that is null out of the text, so the record News carries either the whole document or the changes. A LinkedHashMap keeps the waiting changes in the order in which they were made.
//@varies Gson writes no spaces, so the messages are a little smaller than in Python: 46 and 61 bytes for the changes in place of 50 and 67, and 99,939 bytes for the whole document in place of 100,341. The comparison is the same.
// Sync by differences on a real Postgres: a phone in a tunnel, a lost answer, and a tablet that slept too long.
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static final Gson JSON = new Gson();
    static final Map<String, String> start = new HashMap<>();
    static Connection db;

    record Change(String id, String value) {}
    record News(int last, Map<String, String> whole, List<List<String>> changes) {}

    static void run(String sql, Object... values) throws SQLException {
        try (var s = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) s.setObject(i + 1, values[i]);
            s.execute();
        }
    }

    /** Asks for one number, or gives null if there is no row. */
    static Integer number(String sql, Object... values) throws SQLException {
        try (var s = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) s.setObject(i + 1, values[i]);
            var row = s.executeQuery();
            return row.next() ? row.getInt(1) : null;
        }
    }

    static int push(String changeId, String field, String value) throws SQLException {
        db.setAutoCommit(false);
        try {
            int last = number("SELECT last FROM doc WHERE id = 1 FOR UPDATE");
            Integer old = number("SELECT n FROM change WHERE doc = 1 AND change_id = ?", changeId);
            //@ A repeated change is recognised by its id and gets its old number.
            if (old != null) return old;
            run("INSERT INTO change VALUES (1, ?, ?, ?, ?)", last + 1, changeId, field, value);
            run("UPDATE doc SET last = last + 1, card = jsonb_set(card, ARRAY[?], ?::jsonb) WHERE id = 1", field, JSON.toJson(value));
            return last + 1;
        } finally {
            db.setAutoCommit(true);                                     // this commits. After an error Postgres rolls back instead
        }
    }

    static News pull(int have) throws SQLException {
        try (var s = db.createStatement(); var ask = db.prepareStatement("SELECT field, value FROM change WHERE doc = 1 AND n > ? ORDER BY n")) {
            var doc = s.executeQuery("SELECT last, oldest, card FROM doc WHERE id = 1");
            doc.next();
            int last = doc.getInt("last");
            //@ This device is too far behind, the differences no longer exist.
            if (have < doc.getInt("oldest")) {                          // the changes in between are gone
                return new News(last, JSON.fromJson(doc.getString("card"), new TypeToken<Map<String, String>>() {}), null);
            }
            ask.setInt(1, have);
            List<List<String>> changes = new ArrayList<>();
            for (var row = ask.executeQuery(); row.next(); ) changes.add(List.of(row.getString("field"), row.getString("value")));
            return new News(last, null, changes);
        }
    }

    static class Device {
        final String name;
        final Map<String, String> card = new HashMap<>(start);
        final Map<String, Change> waiting = new LinkedHashMap<>();
        int have = 0, made = 0;

        Device(String name) {
            this.name = name;
        }

        void edit(String field, String value) {
            made++;
            card.put(field, value);
            waiting.put(field, new Change(name + "-" + made, value));
        }

        void show(String field, String value) {
            //@ News about a field that I have changed myself are not shown.
            if (!waiting.containsKey(field)) card.put(field, value);    // my own change comes later and wins
        }

        void sync(boolean answerLost) throws SQLException {
            News news = pull(have);
            if (news.whole() != null) news.whole().forEach(this::show);
            else news.changes().forEach(change -> show(change.get(0), change.get(1)));
            have = news.last();
            for (String field : List.copyOf(waiting.keySet())) {
                int n = push(waiting.get(field).id(), field, waiting.get(field).value());
                //@ The change is saved, but the phone does not know it and keeps it in its list.
                if (answerLost) {
                    System.out.println("  " + name + ": sent " + field + ", saved as " + n + ", and the answer is lost");
                    return;
                }
                waiting.remove(field);
                if (n == have + 1) have = n;                            // otherwise somebody wrote in between: ask again
            }
            String kind = news.whole() != null ? "the whole document" : news.changes().size() + " changes";
            System.out.printf("  %s: got %s, %,d bytes, has up to %d%n", name, kind, JSON.toJson(news).length(), have);
        }

        void sync() throws SQLException {
            sync(false);
        }
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        run("CREATE TABLE doc (id int PRIMARY KEY, last int, oldest int, card jsonb)");
        run("CREATE TABLE change (doc int, n int, change_id text, field text, value text, PRIMARY KEY (doc, n), UNIQUE (doc, change_id))");
        for (int i = 1; i <= 200; i++) start.put("p" + i, "x".repeat(500));     // 200 paragraphs of 500 letters
        run("INSERT INTO doc VALUES (1, 0, 0, ?::jsonb)", JSON.toJson(start));

        Device phone = new Device("phone"), laptop = new Device("laptop"), tablet = new Device("tablet");
        System.out.println("the phone is in a tunnel, both edit");
        phone.edit("p1", "from the phone");
        phone.edit("p7", "seven");
        laptop.edit("p1", "from the laptop");
        laptop.edit("p2", "two");
        laptop.edit("p3", "three");
        laptop.sync();
        System.out.println("the phone comes out, and its first answer is lost");
        phone.sync(true);
        phone.sync();
        laptop.sync();
        System.out.println("  same document: " + phone.card.equals(laptop.card) + " and p1 is " + JSON.toJson(phone.card.get("p1")));
        System.out.println("  changes stored: " + number("SELECT count(*) FROM change") + " for 5 edits");
        System.out.println("old changes are thrown away, then the tablet wakes up");
        //@ The server may forget changes, because the current document contains them.
        run("DELETE FROM change WHERE n <= 4");
        run("UPDATE doc SET oldest = 4");
        tablet.sync();
        System.out.println("  same document: " + tablet.card.equals(laptop.card));
        db.close();
    }
}
