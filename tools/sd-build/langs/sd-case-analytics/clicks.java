//@note In JDBC a transaction begins when setAutoCommit(false) is called, and it ends with commit or rollback. The crash is an exception, as in the Python version. The random numbers of Java are others, but the program prints only the totals, and these do not depend on them.
// 1,000 clicks lie in a log. The counter that reads them falls over three times. Two ways to remember how far it came.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;

public class Main {
    record Click(int id, int ad, int minute) {}                              // the minute in which it happened

    record Key(int ad, int minute) {}

    static class Crash extends Exception {}

    static final int BATCH = 100;
    static final Set<Integer> CRASHES = Set.of(200, 500, 900);
    static final List<Click> log = new ArrayList<>();
    static Connection db;

    static void sql(String... commands) throws SQLException {
        try (var statement = db.createStatement()) {
            for (String command : commands) statement.execute(command);
        }
    }

    static int number(String query) throws SQLException {
        try (var statement = db.createStatement(); var row = statement.executeQuery(query)) {
            row.next();
            return row.getInt(1);
        }
    }

    static List<Click> onlyNew(List<Click> batch) throws SQLException {
        Set<Integer> fresh = new HashSet<>();
        //@ Only ids that are new come back from this command.
        try (var insert = db.prepareStatement("INSERT INTO seen SELECT unnest(?) ON CONFLICT DO NOTHING RETURNING click_id")) {
            insert.setArray(1, db.createArrayOf("int", batch.stream().map(Click::id).toArray()));
            try (var rows = insert.executeQuery()) {
                while (rows.next()) fresh.add(rows.getInt("click_id"));
            }
        }
        return batch.stream().filter(click -> fresh.contains(click.id())).toList();
    }

    static void addUp(List<Click> batch, boolean dedupe) throws SQLException {
        Map<Key, Integer> sums = new HashMap<>();
        for (Click click : dedupe ? onlyNew(batch) : batch) {                // only clicks whose id is new count
            sums.merge(new Key(click.ad(), click.minute()), 1, Integer::sum);
        }
        try (var add = db.prepareStatement("""
                INSERT INTO per_minute VALUES (?, ?, ?)
                ON CONFLICT (ad, minute) DO UPDATE SET clicks = per_minute.clicks + excluded.clicks""")) {
            for (var sum : sums.entrySet()) {
                add.setInt(1, sum.getKey().ad());
                add.setInt(2, sum.getKey().minute());
                add.setInt(3, sum.getValue());
                add.executeUpdate();
            }
        }
    }

    static void step(int at, Set<Integer> crashes, boolean together, boolean dedupe) throws SQLException, Crash {
        //@ One stroke of the pen: the sums, the ids and the place, both or none.
        db.setAutoCommit(!together);
        try {
            addUp(log.subList(at, Math.min(at + BATCH, log.size())), dedupe);
            //@ In the careless way the sums are saved now, and the place is not.
            if (crashes.remove(at)) throw new Crash();
            sql("UPDATE progress SET next = " + (at + BATCH));
            if (together) db.commit();
        } catch (Crash crash) {
            if (together) db.rollback();
            throw crash;
        } finally {
            db.setAutoCommit(true);
        }
    }

    static void count(String name, boolean together, boolean dedupe) throws SQLException {
        sql("TRUNCATE per_minute, progress, seen", "INSERT INTO progress VALUES ('clicks', 0)");
        Set<Integer> crashes = new HashSet<>(CRASHES);
        int restarts = 0;
        for (int at = 0; at < log.size(); at = number("SELECT next FROM progress")) {
            try {
                step(at, crashes, together, dedupe);
            } catch (Crash crash) {
                restarts++;                                                  // a new process starts and reads the table progress
            }
        }
        System.out.printf("%-38s %d restarts, %5d clicks on the bill%n", name, restarts, number("SELECT sum(clicks) FROM per_minute"));
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        //@ The sums, one row for each advertisement and minute.
        sql("CREATE TABLE per_minute (ad int, minute int, clicks int NOT NULL, PRIMARY KEY (ad, minute))",
                //@ The notebook: how far have we read.
                "CREATE TABLE progress (name text PRIMARY KEY, next int NOT NULL)",
                //@ Every click id that was counted.
                "CREATE TABLE seen (click_id int PRIMARY KEY)");
        var random = new Random(7);
        for (int n = 0; n < 1000; n++) log.add(new Click(n, random.nextInt(5), random.nextInt(3)));
        //@ 40 clicks are in the log twice.
        random.ints(0, 1000).distinct().limit(40).forEach(n -> log.add(log.get(n)));       // 40 phones got no answer and sent their click again

        long different = log.stream().map(Click::id).distinct().count();
        System.out.println("true number of clicks: " + different + "   lines in the log: " + log.size());
        count("place saved after the sums", false, false);
        count("place and sums in one transaction", true, false);
        count("the same, and each click id once", true, true);
        db.close();
    }
}
