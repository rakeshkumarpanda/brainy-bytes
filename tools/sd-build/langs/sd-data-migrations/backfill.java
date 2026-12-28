//@note The four customers are threads with a connection of their own. The job stands in a method, and the program passes it on as a method reference.
// Filling a new column in 500,000 rows, first in one go and then in portions, while customers keep writing.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.ThreadLocalRandom;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final int ROWS = 500_000;
    static Connection db;
    static volatile boolean open;                              // the customers go on as long as this is true

    static void execute(String sql, String... values) throws SQLException {
        try (var statement = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) statement.setString(i + 1, values[i]);
            statement.execute();
        }
    }

    /** The first row, all values as text. */
    static List<String> one(String sql) throws SQLException {
        try (var statement = db.createStatement(); var row = statement.executeQuery(sql)) {
            row.next();
            var values = new ArrayList<String>();
            for (int i = 1; i <= row.getMetaData().getColumnCount(); i++) values.add(row.getString(i));
            return values;
        }
    }

    static void fresh() throws SQLException {
        execute("DROP TABLE IF EXISTS person");
        execute("CREATE TABLE person (id int PRIMARY KEY, name text, visits int DEFAULT 0, full_name text)");
        execute("INSERT INTO person (id, name) SELECT n, 'person ' || n FROM generate_series(1, " + ROWS + ") n");
        execute("VACUUM ANALYZE person");
    }

    static Void inOneGo() throws SQLException {
        execute("UPDATE person SET full_name = name WHERE full_name IS NULL");
        return null;
    }

    static Void inPortions() throws SQLException, InterruptedException {
        try (var portion = db.prepareStatement("""
                //@ The next portion after the bookmark. This never becomes slower, unlike OFFSET.
                WITH part AS (SELECT id FROM person WHERE id > ? ORDER BY id LIMIT 2000),
                     done AS (UPDATE person p SET full_name = p.name FROM part
                              //@ Whoever already has a value keeps it. So the job may also run twice.
                              WHERE p.id = part.id AND p.full_name IS NULL)
                SELECT max(id) FROM part""")) {
            //@ Where we are. If the job dies, it goes on from here.
            int last = 0;                                      // the bookmark. A real job saves it in a table
            while (true) {
                portion.setInt(1, last);
                try (var row = portion.executeQuery()) {
                    row.next();
                    last = row.getInt(1);
                    if (row.wasNull()) return null;            // no rows are left
                }
                //@ The brake. A real job looks at the delay of the reading copies here.
                Thread.sleep(5);                               // breathe: the others want the disk too
            }
        }
    }

    /** Changes random rows and returns the longest time that it had to wait. */
    static double customer() throws SQLException, InterruptedException {
        double longest = 0;
        try (var mine = DriverManager.getConnection(URL);
             var visit = mine.prepareStatement("UPDATE person SET visits = visits + 1 WHERE id = ?")) {
            while (open) {
                visit.setInt(1, ThreadLocalRandom.current().nextInt(1, ROWS + 1));
                long start = System.nanoTime();
                visit.executeUpdate();
                longest = Math.max(longest, (System.nanoTime() - start) / 1e6);
                Thread.sleep(2);
            }
        }
        return longest;
    }

    static void race(String title, Callable<Void> job) throws Exception {
        fresh();
        open = true;
        try (var threads = Executors.newFixedThreadPool(4)) {
            var crowd = new ArrayList<Future<Double>>();
            for (int i = 0; i < 4; i++) crowd.add(threads.submit(Main::customer));
            long start = System.nanoTime();
            job.call();
            double took = (System.nanoTime() - start) / 1e9, longest = 0;
            open = false;
            for (var customer : crowd) longest = Math.max(longest, customer.get());
            String left = one("SELECT count(*) FROM person WHERE full_name IS NULL").getFirst();
            System.out.printf("%s: %4.1f s, longest customer %,6.0f ms, rows without a value %s%n", title, took, longest, left);
        }
    }

    public static void main(String[] args) throws Exception {
        db = DriverManager.getConnection(URL);
        race("in one go  ", Main::inOneGo);
        race("in portions", Main::inPortions);

        System.out.println("a copy that passes through the program");
        String both = "SELECT name, full_name FROM person WHERE id = 7";
        fresh();
        //@ The value travels through the program. From now on it can become old.
        String value = one("SELECT name FROM person WHERE id = 7").getFirst();              // 1. the job reads the old value
        execute("UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7");        // 2. a customer changes both
        execute("UPDATE person SET full_name = ? WHERE id = 7", value);                     // 3. the job writes what it read
        System.out.println("   no condition    : " + one(both));
        execute("UPDATE person SET name = 'Asha', full_name = 'Asha' WHERE id = 7");
        //@ The condition is checked at the moment of writing.
        execute("UPDATE person SET full_name = ? WHERE id = 7 AND full_name IS NULL", value);
        System.out.println("   only if empty   : " + one(both));
        db.close();
    }
}
