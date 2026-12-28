//@note The CopyManager of the Postgres driver sends the rows with COPY. The shop runs in a thread of its own with its own two connections, because a JDBC connection serves one thread at a time. An AtomicInteger counts the sales, since both threads read it.
// A large customer moves from the shared database into one of its own, while people go on working.
import java.io.IOException;
import java.io.StringReader;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.FutureTask;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;
import org.postgresql.PGConnection;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final String TABLE = "CREATE TABLE item (tenant_id int, id int, stock int, PRIMARY KEY (tenant_id, id))";
    static final String SELL = "UPDATE item SET stock = stock - 1 WHERE tenant_id = 2 AND id = ?";
    static final AtomicBoolean stop = new AtomicBoolean();
    static final AtomicInteger sold = new AtomicInteger();

    record Item(int tenant, int id, int stock) {}
    record Sums(long rows, long stock, String fingerprint) {}

    static int run(Connection c, String sql, Object... values) throws SQLException {
        try (var s = c.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) s.setObject(i + 1, values[i]);
            s.execute();
            return s.getUpdateCount();
        }
    }

    static List<Item> items(Connection c, String sql, Object value) throws SQLException {
        try (var s = c.prepareStatement(sql)) {
            s.setObject(1, value);
            List<Item> items = new ArrayList<>();
            var rows = s.executeQuery();
            while (rows.next()) items.add(new Item(rows.getInt(1), rows.getInt(2), rows.getInt(3)));
            return items;
        }
    }

    static void copyIn(Connection c, List<Item> items) throws SQLException, IOException {
        var text = new StringBuilder();
        for (Item item : items) text.append(item.tenant()).append('\t').append(item.id()).append('\t').append(item.stock()).append('\n');
        c.unwrap(PGConnection.class).getCopyAPI().copyIn("COPY item FROM STDIN", new StringReader(text.toString()));
    }

    /** The application: it sells one piece after another, and it returns the time of the slowest sale in seconds. */
    static double shop(String newUrl) throws SQLException {
        double slowest = 0;
        try (var a = DriverManager.getConnection(URL); var b = DriverManager.getConnection(newUrl)) {
            a.setAutoCommit(false);
            for (int n = 1; !stop.get(); n = n % 20_000 + 1) {
                long start = System.nanoTime();
                String place;
                //@ Each sale holds the address of the customer while it runs. Many sales can do this at the same time.
                try (var s = a.createStatement(); var row = s.executeQuery("SELECT place FROM home WHERE tenant_id = 2 FOR SHARE")) {
                    row.next();                                 // FOR SHARE: nobody can move the home during this sale
                    place = row.getString(1);
                }
                if (place.equals("shared")) run(a, SELL, n);
                a.commit();
                if (place.equals("own")) run(b, SELL, n);
                sold.incrementAndGet();
                slowest = Math.max(slowest, (System.nanoTime() - start) / 1e9);
            }
        }
        return slowest;
    }

    /** Bring every touched row to its present state. The old side is inside a transaction. */
    static int catchUp(Connection old, Connection own) throws SQLException, IOException {
        List<Integer> ids = new ArrayList<>();
        //@ Take the slips and remove them. Those of sales that are still running are not visible yet and come in the next round.
        try (var s = old.createStatement(); var rows = s.executeQuery("DELETE FROM touched WHERE tenant_id = 2 RETURNING id")) {
            while (rows.next()) ids.add(rows.getInt(1));
        }
        var array = old.createArrayOf("int", ids.toArray());
        List<Item> items = items(old, "SELECT * FROM item WHERE tenant_id = 2 AND id = ANY(?)", array);
        own.setAutoCommit(false);
        run(own, "DELETE FROM item WHERE tenant_id = 2 AND id = ANY(?)", array);
        copyIn(own, items);
        own.setAutoCommit(true);                                // this also commits
        return ids.size();
    }

    static Sums sums(Connection c) throws SQLException {
        //@ Number, sum and a fingerprint of all rows.
        String sql = "SELECT count(*), sum(stock), sum(hashint8(id::bigint * 1000 + stock)) FROM item WHERE tenant_id = 2";
        try (var s = c.createStatement(); var row = s.executeQuery(sql)) {
            row.next();
            return new Sums(row.getLong(1), row.getLong(2), row.getString(3));
        }
    }

    public static void main(String[] args) throws Exception {
        Connection old = DriverManager.getConnection(URL);
        run(old, "DROP DATABASE IF EXISTS own_house WITH (FORCE)");
        run(old, "CREATE DATABASE own_house");
        String newUrl = URL.replace("/" + old.getCatalog(), "/own_house");
        Connection own = DriverManager.getConnection(newUrl);
        run(old, TABLE);
        run(own, TABLE);
        run(old, """
            INSERT INTO item SELECT t, n, 100 FROM generate_series(1, 3) t, generate_series(1, 20000) n;
            CREATE TABLE home (tenant_id int PRIMARY KEY, place text NOT NULL);
            INSERT INTO home VALUES (1, 'shared'), (2, 'shared'), (3, 'shared');
            CREATE TABLE touched (seq bigint GENERATED ALWAYS AS IDENTITY, tenant_id int, id int);
            CREATE FUNCTION note() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN INSERT INTO touched (tenant_id, id) VALUES (COALESCE(NEW.tenant_id, OLD.tenant_id), COALESCE(NEW.id, OLD.id)); RETURN NULL; END $$;
            //@ The slips. They are written from the start, before the first row is copied.
            CREATE TRIGGER note AFTER INSERT OR UPDATE OR DELETE ON item FOR EACH ROW EXECUTE FUNCTION note();
            """);

        Callable<Double> work = () -> shop(newUrl);
        var worker = new FutureTask<>(work);
        Thread.ofPlatform().daemon().start(worker);
        int last = 0, copied = 0;
        while (true) {                                          // 1. copy in small pieces
            //@ Small pieces with a cursor, as in the chapter on API styles.
            List<Item> items = items(old, "SELECT * FROM item WHERE tenant_id = 2 AND id > ? ORDER BY id LIMIT 2000", last);
            if (items.isEmpty()) break;
            copyIn(own, items);
            last = items.getLast().id();
            copied += items.size();
            Thread.sleep(50);
        }
        System.out.printf("1 copied %,d rows, and meanwhile the shop went on selling: %b%n", copied, sold.get() > 100);

        int rounds = 0;
        old.setAutoCommit(false);
        while (catchUp(old, own) > 20 && rounds < 50) {         // 2. catch up until almost nothing is left
            old.commit();
            rounds++;
        }
        old.commit();
        System.out.println("2 caught up, the rest is small: " + (rounds < 50));

        //@ The locked door. It waits until all running sales are finished, and new ones wait outside.
        run(old, "SELECT 1 FROM home WHERE tenant_id = 2 FOR UPDATE");          // 3. close the door for a moment
        catchUp(old, own);
        boolean equal = sums(old).equals(sums(own));
        System.out.println("3 both sides equal: " + equal);
        //@ Only equal sides allow the switch. Otherwise the door opens again at the old place.
        if (equal) run(old, "UPDATE home SET place = 'own' WHERE tenant_id = 2");
        old.commit();
        old.setAutoCommit(true);

        int before = sold.get();
        Thread.sleep(500);
        stop.set(true);
        double slowest = worker.get();
        System.out.println("4 the shop sells in the new house: " + (sold.get() > before));
        System.out.println("  sold pieces missing in the books: " + (sold.get() - (2_000_000 - sums(own).stock())));
        System.out.println("  slowest sale under half a second: " + (slowest < 0.5));
        try (var s = old.createStatement(); var row = s.executeQuery("SELECT count(*) FROM item WHERE tenant_id <> 2")) {
            row.next();
            System.out.println("  the other customers did not move: " + row.getInt(1) + " rows");
        }
        System.out.println("5 days later, remove the old copy:  " + run(old, "DELETE FROM item WHERE tenant_id = 2") + " rows");
        own.close();
        run(old, "DROP DATABASE own_house WITH (FORCE)");
        old.close();
    }
}
