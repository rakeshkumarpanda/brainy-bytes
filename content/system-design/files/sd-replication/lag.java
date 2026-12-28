// 3.5 Replication
// Program "lag" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" lag.java (Java 21 or newer).

// One primary and two standbys. One of them is held back, as if it were busy. We look at what a reader sees.
import java.io.File;
import java.io.IOException;
import java.math.BigDecimal;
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

    record Copy(String name, Connection db) {}

    static List<String> page(Connection server) throws SQLException {
        List<String> words = new ArrayList<>();
        try (var statement = server.createStatement(); var row = statement.executeQuery("SELECT words FROM comments ORDER BY id")) {
            while (row.next()) words.add(row.getString("words"));
        }
        return words;
    }

    /** Take the first copy that has reached this place in the log, else ask the primary. */
    static String readAfter(String lsn, Connection primary, Copy... copies) throws SQLException {
        for (Copy copy : copies) {
            if (one(Boolean.class, copy.db(), "SELECT pg_last_wal_replay_lsn() >= ?::pg_lsn", lsn)) {
                return copy.name() + " " + page(copy.db());
            }
        }
        return "primary " + page(primary);
    }

    public static void main(String[] args) throws Exception {
        try (var c = new Cluster("primary", "near", "far")) {
            c.primary("primary");
            c.standby("near", "primary");
            c.standby("far", "primary");
            Connection primary = c.connect("primary"), near = c.connect("near"), far = c.connect("far");
            execute(primary, "CREATE TABLE comments (id int PRIMARY KEY, name text, words text)");
            String start = one(String.class, primary, "SELECT pg_current_wal_lsn()::text");
            waitFor(near, start);
            waitFor(far, start);
            execute(far, "SELECT pg_wal_replay_pause()");            // still receives the log, does not carry it out

            execute(primary, "INSERT INTO comments VALUES (1, 'Asha', 'Who has the key?')");
            String mine = one(String.class, primary, "SELECT pg_current_wal_lsn()::text");
            waitFor(near, mine);
            System.out.println("1. Asha writes, then reloads on far:  " + page(far));
            System.out.println("2. Bilal opens the page on near:      " + page(near));
            System.out.println("   Bilal reloads, now from far:       " + page(far));

            String there = one(String.class, far, "SELECT pg_last_wal_replay_lsn()::text");
            BigDecimal behind = one(BigDecimal.class, primary, "SELECT pg_wal_lsn_diff(?::pg_lsn, ?::pg_lsn)", mine, there);
            System.out.println("3. far is behind by some bytes:       " + (behind.signum() > 0));

            Copy farCopy = new Copy("far", far), nearCopy = new Copy("near", near);
            System.out.println("4. with a marker, only far to choose: " + readAfter(mine, primary, farCopy));
            System.out.println("   with a marker, both to choose:     " + readAfter(mine, primary, farCopy, nearCopy));
            execute(far, "SELECT pg_wal_replay_resume()");
            waitFor(far, mine);
            System.out.println("5. far has caught up:                 " + readAfter(mine, primary, farCopy));
        }
    }
}
