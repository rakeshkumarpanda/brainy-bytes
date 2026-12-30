// 3.5 Replication
// Program "cluster" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" cluster.java (Java 21 or newer).

// Starts and stops a small family of Postgres 16 servers: one primary and up to two standbys.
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

    record Stock(String item, int pieces) {}

    static List<Stock> stock(Connection db) throws SQLException {
        List<Stock> all = new ArrayList<>();
        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT item, pieces FROM stock ORDER BY item")) {
            while (row.next()) all.add(new Stock(row.getString("item"), row.getInt("pieces")));
        }
        return all;
    }

    public static void main(String[] args) throws Exception {
        try (var c = new Cluster("delhi", "mumbai")) {
            c.primary("delhi");
            Connection delhi = c.connect("delhi");
            execute(delhi, "CREATE TABLE stock (item text PRIMARY KEY, pieces int)");
            execute(delhi, "INSERT INTO stock VALUES ('rice', 40)");
            c.standby("mumbai", "delhi");
            Connection mumbai = c.connect("mumbai");
            System.out.println("in Mumbai: " + stock(mumbai) + "  came with the copy");

            execute(delhi, "INSERT INTO stock VALUES ('salt', 15)");
            execute(delhi, "UPDATE stock SET pieces = 39 WHERE item = 'rice'");
            String lsn = one(String.class, delhi, "SELECT pg_current_wal_lsn()::text");
            waitFor(mumbai, lsn);
            System.out.println("in Mumbai: " + stock(mumbai) + "  came with the log");

            boolean same = one(String.class, mumbai, "SELECT pg_last_wal_replay_lsn()::text").equals(lsn);
            System.out.println("both have reached the same place in the log: " + same);
            try {
                execute(mumbai, "UPDATE stock SET pieces = 38 WHERE item = 'rice'");
            } catch (SQLException e) {
                System.out.println("a write in Mumbai: " + e.getMessage());
            }
            System.out.println("Delhi knows its copies: " + one(String.class, delhi,
                    "SELECT concat_ws(', ', application_name, state, sync_state) FROM pg_stat_replication"));
        }
    }
}
