//@note The writer is a second thread in an ExecutorService, and future.get() waits for its end and passes on its errors. Each small shard has a ReentrantLock.
// Twelve small shards on two databases become twelve small shards on three, while somebody keeps writing.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.Executors;
import java.util.concurrent.locks.ReentrantLock;
import java.util.stream.IntStream;
import java.util.stream.Stream;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    //@ The boxes. A row is assigned to a box for ever, and only the box changes its house.
    static final int SMALL = 12;                    // logical shards. This number never changes.
    static final List<String> LETTERS = List.of("a", "b", "c");

    record Page(int workspace, int id) {}

    static String base;
    static Map<String, Connection> db;
    //@ The list on the wall.
    static final String[] where = new String[SMALL];                            // the map: small shard -> database
    static final List<ReentrantLock> lock = Stream.generate(ReentrantLock::new).limit(SMALL).toList();
    static final Map<Page, Integer> truth = new HashMap<>();
    static volatile boolean stop = false;

    static Map<String, Connection> connectAll() throws SQLException {
        Map<String, Connection> all = new TreeMap<>();
        for (String letter : LETTERS) {
            all.put(letter, DriverManager.getConnection(URL.replace("/" + base + "?", "/" + base + "_" + letter + "?")));
        }
        return all;
    }

    static void execute(Connection db, String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    static void create(Connection db, int s) throws SQLException {
        execute(db, "CREATE SCHEMA s" + s);
        execute(db, "CREATE TABLE s" + s + ".page (workspace int, id int, version int, PRIMARY KEY (workspace, id))");
    }

    static void save(Connection db, int s, Page page, int version, String condition) throws SQLException {
        String sql = "INSERT INTO s" + s + ".page VALUES (?, ?, ?) ON CONFLICT (workspace, id) DO UPDATE SET version = excluded.version" + condition;
        try (var insert = db.prepareStatement(sql)) {
            insert.setInt(1, page.workspace());
            insert.setInt(2, page.id());
            insert.setInt(3, version);
            insert.executeUpdate();
        }
    }

    static Map<Page, Integer> newer(Connection db, int s, int seen) throws SQLException {
        Map<Page, Integer> pages = new HashMap<>();
        //@ Only what is newer than the last round. A real tool reads the changes from the log.
        try (var find = db.prepareStatement("SELECT * FROM s" + s + ".page WHERE version > ?")) {
            find.setInt(1, seen);
            try (var row = find.executeQuery()) {
                while (row.next()) pages.put(new Page(row.getInt("workspace"), row.getInt("id")), row.getInt("version"));
            }
        }
        return pages;
    }

    /** Writes until it is told to stop, and returns its longest wait in milliseconds. */
    static long write() throws SQLException {
        Map<String, Connection> me = connectAll();
        long slowest = 0;
        for (int n = 1; !stop; n++) {
            Page page = new Page(n % 60, n % 7);
            int s = page.workspace() % SMALL;       // in real life the hash of the workspace id
            long began = System.nanoTime();
            //@ In a real system the router holds back writes for this one shard, or the database takes a lock.
            lock.get(s).lock();                     // stands for the short stop of one small shard
            try {
                save(me.get(where[s]), s, page, n, "");
                truth.put(page, n);
            } finally {
                lock.get(s).unlock();
            }
            slowest = Math.max(slowest, (System.nanoTime() - began) / 1_000_000);
        }
        for (Connection c : me.values()) c.close();
        return slowest;
    }

    static void move(int s, String to) throws SQLException {
        Connection old = db.get(where[s]), target = db.get(to);
        create(target, s);
        int seen = 0;
        try {
            //@ Three rounds. The first two run while the writer goes on.
            for (int round = 1; round <= 3; round++) {       // copy, copy what changed since then, then the last bit
                if (round == 3) lock.get(s).lock();
                for (var entry : newer(old, s, seen).entrySet()) {
                    //@ Never write something old over something new.
                    save(target, s, entry.getKey(), entry.getValue(), " WHERE page.version < excluded.version");
                    seen = Math.max(seen, entry.getValue());
                }
            }
            where[s] = to;                          // one entry in the map changes
        } finally {
            if (lock.get(s).isHeldByCurrentThread()) lock.get(s).unlock();
        }
        execute(old, "DROP SCHEMA s" + s + " CASCADE");
    }

    static Map<String, List<Integer>> houses() {
        Map<String, List<Integer>> all = new TreeMap<>();
        for (String letter : LETTERS) all.put(letter, IntStream.range(0, SMALL).filter(s -> where[s].equals(letter)).boxed().toList());
        return all;
    }

    public static void main(String[] args) throws Exception {
        try (Connection admin = DriverManager.getConnection(URL); var threads = Executors.newSingleThreadExecutor()) {
            base = admin.getCatalog();
            try {
                for (String letter : LETTERS) execute(admin, "CREATE DATABASE " + base + "_" + letter);
                db = connectAll();
                for (int s = 0; s < SMALL; s++) {
                    where[s] = LETTERS.get(s % 2);
                    create(db.get(where[s]), s);
                }

                var writer = threads.submit(Main::write);
                Thread.sleep(500);
                System.out.println("before: " + houses());
                for (int s : new int[] {8, 9, 10, 11}) move(s, "c");
                System.out.println("after:  " + houses());
                Thread.sleep(300);
                stop = true;
                long slowest = writer.get();

                Map<Page, Integer> found = new HashMap<>();
                for (int s = 0; s < SMALL; s++) found.putAll(newer(db.get(where[s]), s, 0));
                System.out.println("pages written: " + truth.size() + "  all there with the newest version: " + found.equals(truth));
                System.out.println("small shards moved: 4 of 12, longest wait of a writer below half a second: " + (slowest < 500));
                for (Connection c : db.values()) c.close();
            } finally {
                stop = true;
                for (String letter : LETTERS) execute(admin, "DROP DATABASE IF EXISTS " + base + "_" + letter + " WITH (FORCE)");
            }
        }
    }
}
