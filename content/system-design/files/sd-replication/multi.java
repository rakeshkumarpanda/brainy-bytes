// 3.5 Replication
// Program "multi" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" multi.java (Java 21 or newer).

// Two servers that both accept writes, each one a subscriber of the other. The line between them is cut for a while.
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
import java.util.concurrent.Callable;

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

    static Connection delhi, london;

    static String words(Connection db, int n) throws SQLException {
        try (var find = db.prepareStatement("SELECT words FROM note WHERE id = ?")) {
            find.setInt(1, n);
            try (var row = find.executeQuery()) {
                return row.next() ? row.getString("words") : null;
            }
        }
    }

    static void until(Callable<Boolean> test) throws Exception {
        for (int i = 0; i < 400 && !test.call(); i++) Thread.sleep(50);
    }

    static void line(String state) throws Exception {
        execute(delhi, "ALTER SUBSCRIPTION from_london " + state);
        execute(london, "ALTER SUBSCRIPTION from_delhi " + state);
        long want = state.equals("DISABLE") ? 0 : 1;
        for (Connection db : List.of(delhi, london)) {
            until(() -> one(Long.class, db, "SELECT count(*) FROM pg_stat_subscription WHERE pid IS NOT NULL") == want);
        }
    }

    static void subscribe(Connection db, String other, String port) throws SQLException {
        execute(db, """
                CREATE SUBSCRIPTION from_%s CONNECTION 'host=127.0.0.1 port=%s user=postgres dbname=postgres'
                PUBLICATION changes WITH (copy_data = false, origin = none)""".formatted(other, port));
    }

    static boolean failed() throws SQLException {
        return one(Boolean.class, london, "SELECT apply_error_count > 0 FROM pg_stat_subscription_stats");
    }

    public static void main(String[] args) throws Exception {
        try (var c = new Cluster("delhi", "london")) {
            for (String name : List.of("delhi", "london")) c.primary(name, "wal_level = logical");
            delhi = c.connect("delhi");
            london = c.connect("london");
            for (Connection db : List.of(delhi, london)) {
                execute(db, "CREATE TABLE note (id int PRIMARY KEY, words text)");
                execute(db, "INSERT INTO note VALUES (1, 'draft')");
                execute(db, "CREATE PUBLICATION changes FOR TABLE note");
            }
            subscribe(delhi, "london", c.port.get("london"));
            subscribe(london, "delhi", c.port.get("delhi"));

            execute(delhi, "INSERT INTO note VALUES (2, 'from Delhi')");
            execute(london, "INSERT INTO note VALUES (3, 'from London')");
            until(() -> words(london, 2) != null && words(delhi, 3) != null);
            System.out.println("both write, no quarrel:  Delhi has " + words(delhi, 3) + " / London has " + words(london, 2));

            line("DISABLE");
            execute(delhi, "UPDATE note SET words = 'Delhi version' WHERE id = 1");
            execute(london, "UPDATE note SET words = 'London version' WHERE id = 1");
            line("ENABLE");
            until(() -> words(delhi, 1).equals("London version") && words(london, 1).equals("Delhi version"));
            Thread.sleep(1000);
            System.out.println("the same note, changed on both sides while the line was cut");
            System.out.println("   Delhi now says:  " + words(delhi, 1));
            System.out.println("   London now says: " + words(london, 1));

            line("DISABLE");
            execute(delhi, "INSERT INTO note VALUES (4, 'four from Delhi')");
            execute(london, "INSERT INTO note VALUES (4, 'four from London')");
            execute(delhi, "INSERT INTO note VALUES (5, 'five from Delhi')");
            execute(delhi, "ALTER SUBSCRIPTION from_london ENABLE");
            execute(london, "ALTER SUBSCRIPTION from_delhi ENABLE");
            until(Main::failed);
            System.out.println("the same new number on both sides");
            System.out.println("   errors counted in London: " + failed());
            System.out.println("   note 5 arrived in London: " + words(london, 5));
        }
    }
}
