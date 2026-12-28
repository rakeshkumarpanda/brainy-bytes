//@note A picture keeps its counts in a table, and the method show reads them into a TreeMap, which sorts by the name of the dish.
// One list of events, two pictures made from it. One is late, one is wrong and is painted again.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    static Connection db;

    static void execute(String sql, Object... values) throws SQLException {
        try (var statement = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) statement.setObject(i + 1, values[i]);
            statement.execute();
        }
    }

    /** The first value of the first row, a number. */
    static int number(String sql, Object... values) throws SQLException {
        try (var statement = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) statement.setObject(i + 1, values[i]);
            try (var row = statement.executeQuery()) {
                row.next();
                return row.getInt(1);
            }
        }
    }

    static int happened(String type, String dish) throws SQLException {
        return number("INSERT INTO event (type, data) VALUES (?, jsonb_build_object('dish', ?)) RETURNING nr", type, dish);
    }

    static Map<String, Integer> counts(String table) throws SQLException {
        Map<String, Integer> sold = new TreeMap<>();
        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT dish, sold FROM " + table)) {
            while (row.next()) sold.put(row.getString("dish"), row.getInt("sold"));
        }
        return sold;
    }

    /** Reads the events in order and keeps one table. Table and place change in one transaction. */
    static class Picture {
        record Event(int nr, String type, String dish) {}

        final String table;
        final boolean countCancelled;

        Picture(String table, boolean countCancelled) throws SQLException {
            this.table = table;
            this.countCancelled = countCancelled;
            execute("CREATE TABLE " + table + " (dish text PRIMARY KEY, sold int)");
            execute("INSERT INTO place VALUES (?, 0)", table);
        }

        int place() throws SQLException {
            return number("SELECT nr FROM place WHERE reader = ?", table);
        }

        List<Event> next(int atMost) throws SQLException {
            List<Event> events = new ArrayList<>();
            try (var find = db.prepareStatement("SELECT nr, type, data->>'dish' FROM event WHERE nr > ? ORDER BY nr LIMIT ?")) {
                find.setInt(1, place());
                find.setInt(2, atMost);
                try (var row = find.executeQuery()) {
                    while (row.next()) events.add(new Event(row.getInt(1), row.getString(2), row.getString(3)));
                }
            }
            return events;
        }

        int catchUp(int atMost) throws SQLException {
            //@ The table and the place change together, so nothing is counted twice after a crash.
            db.setAutoCommit(false);
            try {
                List<Event> events = next(atMost);
                for (Event event : events) {
                    //@ With countCancelled the cancellation is ignored. This is the mistake.
                    int change = event.type().equals("Ordered") ? 1 : countCancelled ? 0 : -1;
                    execute("INSERT INTO " + table + " VALUES (?, ?) ON CONFLICT (dish) DO UPDATE SET sold = " + table + ".sold + ?",
                        event.dish(), change, change);
                }
                //@ The same transaction as the counts.
                if (!events.isEmpty()) execute("UPDATE place SET nr = ? WHERE reader = ?", events.getLast().nr(), table);
                db.commit();
                return events.size();
            } finally {
                db.rollback();                                       // does nothing after a commit
                db.setAutoCommit(true);
            }
        }

        Map<String, Integer> show() throws SQLException {
            return counts(table);
        }
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        execute("CREATE TABLE event (nr int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, type text, data jsonb)");
        //@ How far each picture has read.
        execute("CREATE TABLE place (reader text PRIMARY KEY, nr int)");

        var sales = new Picture("sales", true);                      // the programmer forgot that orders can be cancelled
        for (String dish : List.of("dosa", "idli", "dosa", "vada", "dosa")) happened("Ordered", dish);
        happened("Cancelled", "dosa");
        sales.catchUp(1000);
        System.out.println("picture: " + sales.show());

        //@ The write side returns the number of the new event.
        int mine = happened("Ordered", "idli");
        System.out.println("my order is event " + mine + ", the picture is at " + sales.place() + ": " + sales.show());
        //@ Wait for the picture, not for a fixed time.
        while (sales.place() < mine) sales.catchUp(1);               // wait until the picture has seen my own change
        System.out.println("after waiting, the picture is at " + sales.place() + ": " + sales.show());

        //@ A second picture, painted from event 1.
        var better = new Picture("sales_v2", false);                 // a new table beside the old one
        int rounds = 0;
        while (better.catchUp(3) > 0) rounds++;
        System.out.println("painted again in " + rounds + " rounds: " + better.show());
        db.setAutoCommit(false);
        execute("DROP TABLE sales");
        //@ Both changes become visible in one moment.
        execute("ALTER TABLE sales_v2 RENAME TO sales");
        db.commit();
        System.out.println("readers now see: " + counts("sales"));
        db.close();
    }
}
