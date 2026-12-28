//@note The customer is a second thread with a connection of its own. JDBC gives every value of a row back by its number, beginning with 1.
// Thirteen changes on a table with a million rows, while one customer keeps writing. How long is the customer locked out?
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Executors;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final List<String> STRENGTH =
            List.of("AccessExclusive", "Exclusive", "ShareRowExclusive", "Share", "ShareUpdateExclusive", "RowExclusive");
    static Connection db;
    static volatile boolean open;                              // the customer goes on as long as this is true

    record Change(String name, String sql) {}

    static final List<Change> CHANGES = List.of(
            new Change("add a column with a fixed default    ", "ALTER TABLE person ADD COLUMN level int DEFAULT 1"),
            //@ Each row needs a value of its own, so there is no way around writing.
            new Change("add a column with a random default   ", "ALTER TABLE person ADD COLUMN code uuid DEFAULT gen_random_uuid()"),
            new Change("allow longer names, 40 to 80         ", "ALTER TABLE person ALTER COLUMN name TYPE varchar(80)"),
            new Change("int becomes bigint                   ", "ALTER TABLE person ALTER COLUMN visits TYPE bigint"),
            //@ Reads the whole table with the door shut.
            new Change("NOT NULL                             ", "ALTER TABLE person ALTER COLUMN visits SET NOT NULL"),
            //@ Check only what comes from now on, and leave the old rows for later.
            new Change("CHECK city IS NOT NULL, NOT VALID    ", "ALTER TABLE person ADD CONSTRAINT c1 CHECK (city IS NOT NULL) NOT VALID"),
            new Change("   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT c1"),
            new Change("   then NOT NULL, already proved     ", "ALTER TABLE person ALTER COLUMN city SET NOT NULL"),
            new Change("foreign key, checked at once         ", "ALTER TABLE person ADD CONSTRAINT f1 FOREIGN KEY (city) REFERENCES city"),
            new Change("foreign key, NOT VALID               ", "ALTER TABLE person ADD CONSTRAINT f2 FOREIGN KEY (city) REFERENCES city NOT VALID"),
            new Change("   then VALIDATE CONSTRAINT          ", "ALTER TABLE person VALIDATE CONSTRAINT f2"),
            new Change("CREATE INDEX                         ", "CREATE INDEX i1 ON person (name)"),
            //@ The only one that cannot run inside a transaction.
            new Change("CREATE INDEX CONCURRENTLY            ", "CREATE INDEX CONCURRENTLY i2 ON person (name)"));

    static void execute(Connection connection, String sql) throws SQLException {
        try (var statement = connection.createStatement()) {
            statement.execute(sql);
        }
    }

    /** The first column of all rows. */
    static List<String> column(String sql) throws SQLException {
        var values = new ArrayList<String>();
        try (var statement = db.createStatement(); var row = statement.executeQuery(sql)) {
            while (row.next()) values.add(row.getString(1));
        }
        return values;
    }

    //@ One person who writes the same row again and again and measures how long it takes.
    static double customer() throws SQLException, InterruptedException {
        double longest = 0;
        try (var mine = DriverManager.getConnection(URL)) {
            while (open) {
                long start = System.nanoTime();
                execute(mine, "UPDATE person SET name = 'Asha' WHERE id = 7");
                longest = Math.max(longest, (System.nanoTime() - start) / 1e6);
                Thread.sleep(2);
            }
        }
        return longest;
    }

    /** Run it once in a transaction that is taken back, and look which lock it holds on the table. */
    //@ We run the command once in a transaction, look into pg_locks, and take it back.
    static String lock(String sql) throws SQLException {
        execute(db, "BEGIN");
        execute(db, sql);
        var held = column("SELECT mode FROM pg_locks WHERE pid = pg_backend_pid() AND relation = 'person'::regclass");
        execute(db, "ROLLBACK");
        return STRENGTH.stream().filter(m -> held.contains(m + "Lock")).findFirst().orElse("none");
    }

    static String fileOnDisk() throws SQLException {
        //@ The name of the file on disk. If it changes, the table was written anew.
        return column("SELECT pg_relation_filenode('person')").getFirst();
    }

    public static void main(String[] args) throws Exception {
        db = DriverManager.getConnection(URL);
        execute(db, "CREATE TABLE city (id int PRIMARY KEY)");
        execute(db, "INSERT INTO city SELECT generate_series(1, 100)");
        execute(db, "CREATE TABLE person (id int PRIMARY KEY, name varchar(40), city int, visits int)");
        execute(db, "INSERT INTO person SELECT n, 'person ' || n, n % 100 + 1, 0 FROM generate_series(1, 1000000) n");
        execute(db, "VACUUM ANALYZE person");

        System.out.println("change                                  lock                  new file  customer waited");
        try (var threads = Executors.newSingleThreadExecutor()) {
            for (var change : CHANGES) {
                String sql = change.sql();
                String mode = sql.contains("CONCURRENTLY") ? "ShareUpdateExclusive" : lock(sql);
                open = true;
                var waited = threads.submit(Main::customer);
                Thread.sleep(100);
                String before = fileOnDisk();
                execute(db, sql);
                String after = fileOnDisk();
                Thread.sleep(50);
                open = false;
                System.out.printf("%s   %-20s  %-3s     %,8.0f ms%n",
                        change.name(), mode, before.equals(after) ? "no" : "yes", waited.get());
            }
        }
        db.close();
    }
}
