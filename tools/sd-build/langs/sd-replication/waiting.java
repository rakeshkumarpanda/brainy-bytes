//@note The first part, up to the method waitFor, is the helper of the first program of this chapter. A virtual thread looks after the hanging order. JDBC does not throw the warning of the server, it leaves it at the statement, and getWarnings reads it there.
// What a commit waits for. A standby that is slow at carrying out, and one that has stopped answering.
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
import java.util.concurrent.Executors;
import org.postgresql.util.PSQLWarning;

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

    static Connection db, watcher, standby;

    static void order(int n, String level) throws SQLException {
        execute(db, "SET synchronous_commit = '" + level + "'");
        try (var insert = db.prepareStatement("INSERT INTO orders VALUES (?)")) {
            insert.setInt(1, n);
            insert.executeUpdate();
            if (insert.getWarnings() instanceof PSQLWarning warning) {
                System.out.println("   warning: " + warning.getServerErrorMessage().getDetail());
            }
        }
        String here = one(String.class, watcher, "SELECT pg_current_wal_flush_lsn()::text");
        //@ How far the standby has written the log to its disk.
        boolean hasLog = one(Boolean.class, standby, "SELECT pg_last_wal_receive_lsn() >= ?::pg_lsn", here);
        boolean visible = one(Boolean.class, standby, "SELECT count(*) = 1 FROM orders WHERE id = ?", n);
        System.out.printf("   order %d, %-12s confirmed. In the log of the standby: %s, visible there: %s%n", n, level, hasLog, visible);
    }

    static void signal(String name, int pid) throws IOException, InterruptedException {
        new ProcessBuilder("kill", "-" + name, String.valueOf(pid)).inheritIO().start().waitFor();
    }

    public static void main(String[] args) throws Exception {
        try (var c = new Cluster("primary", "standby")) {
            c.primary("primary");
            c.standby("standby", "primary");
            db = c.connect("primary");
            watcher = c.connect("primary");
            standby = c.connect("standby");
            execute(db, "CREATE TABLE orders (id int PRIMARY KEY)");
            //@ Without this name, no commit ever waits for a standby.
            execute(db, "ALTER SYSTEM SET synchronous_standby_names = 'standby'");   // from now on, commits wait for it
            execute(db, "SELECT pg_reload_conf()");
            while (!one(String.class, watcher, "SELECT sync_state FROM pg_stat_replication").equals("sync")) Thread.sleep(50);

            System.out.println("the standby receives, but is held back in carrying out");
            waitFor(standby, one(String.class, db, "SELECT pg_current_wal_lsn()::text"));
            //@ Receiving goes on, carrying out stops.
            execute(standby, "SELECT pg_wal_replay_pause()");
            order(1, "on");
            execute(standby, "SELECT pg_wal_replay_resume()");
            System.out.println("the standby is healthy again");
            order(2, "remote_apply");

            System.out.println("the standby is frozen, and the connection still looks open");
            int receiver = one(Integer.class, standby, "SELECT pid FROM pg_stat_wal_receiver");
            //@ Freezes the process. It neither answers nor closes the connection.
            signal("STOP", receiver);
            order(3, "local");

            int session = one(Integer.class, db, "SELECT pg_backend_pid()");
            try (var threads = Executors.newVirtualThreadPerTaskExecutor()) {
                var patience = threads.submit(() -> {
                    Thread.sleep(2000);
                    String what = one(String.class, watcher, "SELECT wait_event FROM pg_stat_activity WHERE pid = ?", session);
                    System.out.println("   order 4 is still waiting after 2 seconds, for " + what);
                    //@ What an administrator does when a session hangs.
                    return one(Boolean.class, watcher, "SELECT pg_cancel_backend(?)", session);
                });
                order(4, "on");
                patience.get();
            }
            signal("CONT", receiver);
        }
    }
}
