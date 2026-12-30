//@note The door is a ReadWriteLock. Every sale holds the read lock, and many may hold it at the same time. The move takes the write lock, which it gets only when the last sale has ended, and until it gives the lock back every new sale waits.
// Moving a table to another Postgres server while the shop goes on selling. Logical replication carries the changes.
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.attribute.PosixFilePermissions;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.locks.ReentrantReadWriteLock;

public class Main {
    static final String BIN = System.getenv().getOrDefault("SD_PG_BIN", "/usr/lib/postgresql/16/bin");
    static final String[] PORTS = System.getenv().getOrDefault("SD_PG_PORTS", "5522 5523").split(" ");
    static final List<String> AS = System.getProperty("user.name").equals("root")
            ? List.of("runuser", "-u", "postgres", "--") : List.of();
    static Path home;

    static void tool(String name, String where, String... args) throws IOException, InterruptedException {
        List<String> command = new ArrayList<>(AS);
        command.addAll(List.of(BIN + "/" + name, "-D", home + "/" + where));
        command.addAll(List.of(args));
        var process = new ProcessBuilder(command).directory(new File("/tmp"))
                .redirectOutput(ProcessBuilder.Redirect.DISCARD).redirectError(ProcessBuilder.Redirect.INHERIT).start();
        if (process.waitFor() != 0) throw new IOException(name + " failed");
    }

    static Connection connect(String port) throws SQLException {
        return DriverManager.getConnection("jdbc:postgresql://127.0.0.1:" + port + "/postgres?user=postgres");
    }

    static void execute(Connection db, String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    static String one(Connection db, String sql) throws SQLException {
        try (var statement = db.createStatement(); var row = statement.executeQuery(sql)) {
            return row.next() ? row.getString(1) : null;
        }
    }

    //@ A fingerprint over all rows, in the order of the key.
    static final String SUM = "SELECT count(*) || ' rows, ' || left(md5(string_agg(id || ':' || rupees, ',' ORDER BY id)), 8) FROM sale";
    static final ReentrantReadWriteLock DOOR = new ReentrantReadWriteLock();
    static volatile String target = PORTS[0];
    static volatile int sold = 0;
    static volatile boolean over = false;

    /** Sells all the time, at the server that counts now. Returns the longest time that a customer had to wait. */
    static double shop() throws SQLException {
        double longest = 0;
        while (!over) {
            long start = System.nanoTime();
            //@ Customers do not get an error during the switch. They wait a moment.
            DOOR.readLock().lock();                                    // the door is shut only during the switch
            try (var db = connect(target)) {
                execute(db, "INSERT INTO sale (rupees) VALUES (50)");
                if (sold % 5 == 0) execute(db, "UPDATE sale SET rupees = rupees + 1 WHERE id = 7");
            } finally {
                DOOR.readLock().unlock();
            }
            sold++;
            longest = Math.max(longest, (System.nanoTime() - start) / 1e9);
        }
        return longest;
    }

    static void waitFor(Callable<Boolean> what) throws Exception {
        while (!what.call()) Thread.sleep(20);
    }

    static void move(Connection old, Connection fresh) throws Exception {
        for (var db : List.of(old, fresh)) execute(db, "CREATE TABLE sale (id bigserial PRIMARY KEY, rupees int)");
        execute(old, "INSERT INTO sale (rupees) SELECT 40 FROM generate_series(1, 200000)");
        try (var threads = Executors.newSingleThreadExecutor()) {
            var seller = threads.submit(Main::shop);

            //@ The old server is ready to tell others about this table.
            execute(old, "CREATE PUBLICATION move FOR TABLE sale");
            String link = "host=127.0.0.1 port=" + PORTS[0] + " user=postgres";
            //@ The new server copies the rows and then follows the changes.
            execute(fresh, "CREATE SUBSCRIPTION move CONNECTION '" + link + "' PUBLICATION move");
            //@ r stands for ready: the copy is finished and has caught up with the diary.
            waitFor(() -> "r".equals(one(fresh, "SELECT srsubstate FROM pg_subscription_rel")));
            System.out.println("first copy finished, the shop is selling: " + (sold > 0));
            Thread.sleep(1000);

            String gap;
            //@ From here on nobody may write to the old server.
            DOOR.writeLock().lock();                                   // 1. shut the door, the last sale has ended
            try {
                String end = one(old, "SELECT pg_current_wal_lsn()");
                // 2. the rest arrives
                //@ We compare places in the log and do not trust a pause of some seconds.
                waitFor(() -> "t".equals(one(old, "SELECT confirmed_flush_lsn >= '" + end + "' FROM pg_replication_slots")));
                //@ Equal number and equal fingerprint. If not, we open the door again at the old server.
                System.out.println("old server: " + one(old, SUM));    // 3. compare
                System.out.println("new server: " + one(fresh, SUM));
                System.out.println("next number on the new server: " + one(fresh, "SELECT last_value FROM sale_id_seq"));
                try {
                    execute(fresh, "INSERT INTO sale (rupees) VALUES (50)");
                } catch (SQLException e) {
                    System.out.println("a sale on the new server: " + e.getMessage().lines().findFirst().orElse(""));
                }
                gap = one(fresh, "SELECT max(id) + 1000 FROM sale");
                //@ The counter that gives out new numbers was never copied.
                one(fresh, "SELECT setval('sale_id_seq', " + gap + ")");        // 4. the counter, with some room
                execute(fresh, "DROP SUBSCRIPTION move");
                //@ One value in a setting. All customers go to the new server from now on.
                target = PORTS[1];                                     // 5. the switch
            } finally {
                DOOR.writeLock().unlock();
            }
            Thread.sleep(300);
            over = true;
            double longest = seller.get();
            boolean sells = "t".equals(one(fresh, "SELECT count(*) > 0 FROM sale WHERE id > " + gap));
            boolean all = Integer.parseInt(one(fresh, "SELECT count(*) FROM sale")) == 200_000 + sold;
            System.out.println("the new server sells: " + sells);
            System.out.printf("every sale is somewhere: %b, longest wait %.1f s%n", all, longest);
        } finally {
            over = true;                                               // also after an error the seller goes home
        }
    }

    public static void main(String[] args) throws Exception {
        home = Files.createTempDirectory(Path.of("/tmp"), "pg-move-");
        Files.setPosixFilePermissions(home, PosixFilePermissions.fromString("rwxrwxrwx"));
        var servers = List.of("old", "new");
        try {
            for (String where : servers) {
                tool("initdb", where, "-U", "postgres", "-A", "trust");
                String settings = "-p " + PORTS[servers.indexOf(where)] + " -k /tmp -c wal_level=logical";
                tool("pg_ctl", where, "-w", "-l", home + "/" + where + ".log", "-o", settings, "start");
            }
            try (var old = connect(PORTS[0]); var fresh = connect(PORTS[1])) {
                move(old, fresh);
            }
        } finally {
            for (String where : servers) tool("pg_ctl", where, "-m", "immediate", "stop");
            try (var files = Files.walk(home)) {
                files.sorted(Comparator.reverseOrder()).map(Path::toFile).forEach(File::delete);
            }
        }
    }
}
