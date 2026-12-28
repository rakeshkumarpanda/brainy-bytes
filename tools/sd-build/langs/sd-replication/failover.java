//@note The first part, up to the method waitFor, is the helper of the first program of this chapter.
// A failover that loses orders, two primaries at the same time, and the repair with pg_rewind.
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.PosixFilePermissions;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

public class Main {
    /** Starts and stops a small family of Postgres 16 servers: one primary and up to two standbys. */
    static class Cluster implements AutoCloseable {
        static final String BIN = System.getenv().getOrDefault("SD_PG_BIN", "/usr/lib/postgresql/16/bin");
        static final String[] PORTS = System.getenv().getOrDefault("SD_PG_PORTS", "5522 5523 5524").split(" ");
        static final List<String> AS = System.getProperty("user.name").equals("root")
                ? List.of("runuser", "-u", "postgres", "--") : List.of();

        final Path home;
        final Map<String, String> port = new LinkedHashMap<>();
        final List<Connection> open = new ArrayList<>();

        Cluster(String... names) throws IOException {
            home = Files.createTempDirectory(Path.of("/tmp"), "pg-family-");
            Files.setPosixFilePermissions(home, PosixFilePermissions.fromString("rwxrwxrwx"));
            for (int i = 0; i < names.length; i++) port.put(names[i], PORTS[i]);
        }

        String run(String tool, String... args) throws IOException, InterruptedException {
            List<String> command = new ArrayList<>(AS);
            command.add(BIN + "/" + tool);
            command.addAll(List.of(args));
            Process process = new ProcessBuilder(command).directory(new File("/tmp")).redirectErrorStream(true).start();
            String said = new String(process.getInputStream().readAllBytes());
            if (process.waitFor() != 0) throw new IOException(said);
            return said;
        }

        String dir(String name) {
            return home + "/" + name;
        }

        void start(String name, String... settings) throws IOException, InterruptedException {
            String lines = "port = " + port.get(name) + "\n" + String.join("\n", settings) + "\n";
            Files.writeString(Path.of(dir(name), "postgresql.auto.conf"), lines, StandardOpenOption.APPEND);
            run("pg_ctl", "-D", dir(name), "-w", "-l", dir(name) + ".log", "start");
        }

        void primary(String name, String... settings) throws IOException, InterruptedException {
            run("initdb", "-D", dir(name), "-U", "postgres", "-A", "trust");
            List<String> all = new ArrayList<>(List.of(settings));
            all.add("listen_addresses = '127.0.0.1'");
            all.add("unix_socket_directories = '/tmp'");
            all.add("wal_log_hints = on");
            start(name, all.toArray(String[]::new));
        }

        void standby(String name, String source) throws IOException, InterruptedException {
            // copies all files of the running primary, and -R writes down where to stream from
            run("pg_basebackup", "-D", dir(name), "-R", "-X", "stream", "-c", "fast", "-d",
                    "host=127.0.0.1 port=" + port.get(source) + " user=postgres application_name=" + name);
            start(name);
        }

        void stop(String name, String how) throws IOException, InterruptedException {
            run("pg_ctl", "-D", dir(name), "-m", how, "stop");
        }

        void promote(String name) throws IOException, InterruptedException {
            run("pg_ctl", "-D", dir(name), "-w", "promote");
        }

        Connection connect(String name) throws SQLException {
            Connection db = DriverManager.getConnection("jdbc:postgresql://127.0.0.1:" + port.get(name) + "/postgres?user=postgres");
            open.add(db);
            return db;
        }

        @Override
        public void close() throws IOException, InterruptedException, SQLException {
            for (Connection db : open) db.close();
            for (String name : port.keySet()) {
                try {
                    stop(name, "immediate");
                } catch (IOException e) {
                    // it was not running
                }
            }
            try (var files = Files.walk(home)) {
                files.sorted(Comparator.reverseOrder()).map(Path::toFile).forEach(File::delete);
            }
        }
    }

    static void execute(Connection db, String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    /** The first value of the first row. */
    static <T> T one(Class<T> type, Connection db, String sql, Object... args) throws SQLException {
        try (var question = db.prepareStatement(sql)) {
            for (int i = 0; i < args.length; i++) question.setObject(i + 1, args[i]);
            try (var row = question.executeQuery()) {
                row.next();
                return type.cast(row.getObject(1));
            }
        }
    }
    static void waitFor(Connection db, String lsn) throws SQLException, InterruptedException {
        while (!one(Boolean.class, db, "SELECT pg_last_wal_replay_lsn() >= ?::pg_lsn", lsn)) Thread.sleep(10);
    }

    /** The orders of one server, from the number to the thing. */
    static Map<Integer, String> orders(Connection db) throws SQLException {
        Map<Integer, String> all = new TreeMap<>();
        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT id, what FROM orders")) {
            while (row.next()) all.put(row.getInt("id"), row.getString("what"));
        }
        return all;
    }

    static String text(Map<Integer, String> orders) {
        return orders.entrySet().stream().map(e -> e.getKey() + ":" + e.getValue()).collect(Collectors.joining(" "));
    }

    static boolean standby(Connection db) throws SQLException {
        //@ The question that a driver or a proxy asks: false means that I accept writes.
        return one(Boolean.class, db, "SELECT pg_is_in_recovery()");
    }

    public static void main(String[] args) throws Exception {
        try (var c = new Cluster("east", "west")) {
            //@ Keep enough old log, so that the repair can find the place where the two went apart.
            c.primary("east", "wal_keep_size = '256MB'");
            c.standby("west", "east");
            Connection east = c.connect("east"), west = c.connect("west");
            execute(east, "CREATE TABLE orders (id int PRIMARY KEY, what text)");
            execute(east, "INSERT INTO orders VALUES (1, 'tea'), (2, 'rice'), (3, 'salt')");
            waitFor(west, one(String.class, east, "SELECT pg_current_wal_lsn()::text"));

            // the line between the two is cut. West stops receiving, and both keep running.
            //@ The standby no longer knows where to listen. For it, the line is cut.
            execute(west, "ALTER SYSTEM SET primary_conninfo = ''");
            execute(west, "SELECT pg_reload_conf()");
            while (one(Long.class, west, "SELECT count(*) FROM pg_stat_wal_receiver") > 0) Thread.sleep(10);
            execute(east, "INSERT INTO orders VALUES (4, 'lamp')");
            execute(east, "INSERT INTO orders VALUES (5, 'pen')");
            System.out.println("east has confirmed:    " + text(orders(east)));

            //@ The standby stops following and begins a history of its own, a new timeline.
            c.promote("west");                                       // the watchman cannot reach east, so west takes over
            execute(west, "INSERT INTO orders VALUES (4, 'soap')");
            execute(west, "INSERT INTO orders VALUES (5, 'milk')");
            execute(east, "INSERT INTO orders VALUES (6, 'cup')");   // some customers still reach east
            Map<Integer, String> a = orders(east), b = orders(west);
            System.out.println("two primaries:   east  " + text(a));
            System.out.println("                 west  " + text(b));
            System.out.println("still a standby? east  " + standby(east) + "  west " + standby(west));

            List<Integer> different = a.keySet().stream().filter(id -> b.containsKey(id) && !a.get(id).equals(b.get(id))).toList();
            List<Integer> onlyEast = a.keySet().stream().filter(id -> !b.containsKey(id)).toList();
            System.out.println("one number, two orders: " + different + "  only in east: " + onlyEast);

            // the repair: east has to follow west. The orders that only east knows were saved in a above.
            c.stop("east", "fast");
            //@ Sets the pages of East back to the state of West. The changes that only East had are gone.
            String said = c.run("pg_rewind", "-D", c.dir("east"), "-R", "--source-server",
                    "host=127.0.0.1 port=" + c.port.get("west") + " user=postgres dbname=postgres");
            String timeline = Pattern.compile("timeline \\d+").matcher(said).results().findFirst().orElseThrow().group();
            System.out.println("pg_rewind:             they diverged on " + timeline + " / " + said.substring(said.lastIndexOf(": ") + 2).strip());
            c.start("east");
            east = c.connect("east");
            waitFor(east, one(String.class, west, "SELECT pg_current_wal_lsn()::text"));
            System.out.println("after it:        east  " + text(orders(east)));
            System.out.println("still a standby? east  " + standby(east));
        }
    }
}
