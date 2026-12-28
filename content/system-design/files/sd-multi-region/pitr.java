// 7.5 Several regions and disaster recovery
// Program "pitr" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" pitr.java (Java 21 or newer).

// A wrong DELETE, an obedient replica, and a journey back in time. Three real Postgres 16 servers.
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
import java.util.List;
import java.util.Map;

public class Main {
    static final String BIN = System.getenv().getOrDefault("SD_PG_BIN", "/usr/lib/postgresql/16/bin");
    static final String[] PORTS = System.getenv().getOrDefault("SD_PG_PORTS", "5522 5523 5524").split(" ");
    static final List<String> AS = System.getProperty("user.name").equals("root")
            ? List.of("runuser", "-u", "postgres", "--") : List.of();
    static final List<Connection> OPEN = new ArrayList<>();
    static Path home, archive;

    static void tool(String name, String... args) throws IOException, InterruptedException {
        List<String> command = new ArrayList<>(AS);
        command.add(BIN + "/" + name);
        command.addAll(List.of(args));
        Path said = home.resolve("said.txt");
        var process = new ProcessBuilder(command).directory(new File("/tmp"))
                .redirectErrorStream(true).redirectOutput(said.toFile()).start();
        if (process.waitFor() != 0) throw new IOException(Files.readString(said));
    }

    static Connection start(String name, String port, Map<String, String> settings)
            throws IOException, InterruptedException, SQLException {
        var text = new StringBuilder("port = " + port + "\nlisten_addresses = '127.0.0.1'\nunix_socket_directories = '/tmp'\n");
        settings.forEach((key, value) -> text.append(key + " = '" + value + "'\n"));
        Files.writeString(home.resolve(name + "/postgresql.auto.conf"), text, StandardOpenOption.APPEND);
        tool("pg_ctl", "-D", home + "/" + name, "-w", "-l", home + "/" + name + ".log", "start");
        var db = DriverManager.getConnection("jdbc:postgresql://127.0.0.1:" + port + "/postgres?user=postgres");
        OPEN.add(db);
        return db;
    }

    static void execute(Connection db, String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    static String one(Connection db, String sql) throws SQLException {
        try (var statement = db.createStatement(); var row = statement.executeQuery(sql)) {
            row.next();
            return row.getString(1);
        }
    }

    static String orders(Connection db) throws SQLException {
        return one(db, "SELECT count(*) FROM orders");
    }

    static void add(Connection db, int n) throws SQLException {
        execute(db, "INSERT INTO orders (item) SELECT 'tea' FROM generate_series(1, " + n + ")");
    }

    static void story() throws IOException, InterruptedException, SQLException {
        String link = "host=127.0.0.1 port=" + PORTS[0] + " user=postgres";
        tool("initdb", "-D", home + "/shop", "-U", "postgres", "-A", "trust");
        var shop = start("shop", PORTS[0], Map.of("archive_mode", "on",
                "archive_command", "test ! -f " + archive + "/%f && cp %p " + archive + "/%f"));
        execute(shop, "CREATE TABLE orders (id serial PRIMARY KEY, item text)");
        add(shop, 1000);
        tool("pg_basebackup", "-D", home + "/nightly", "-c", "fast", "-d", link);
        System.out.println("night:     base backup taken with " + orders(shop) + " orders");
        tool("pg_basebackup", "-D", home + "/replica", "-R", "-c", "fast", "-d", link);
        var replica = start("replica", PORTS[1], Map.of("archive_mode", "off"));

        add(shop, 250);
        String good = one(shop, "SELECT clock_timestamp()");          // we note the time, as a log of the app would
        Thread.sleep(200);
        System.out.println("day:       the shop has " + orders(shop) + " orders");
        execute(shop, "DELETE FROM orders");                          // somebody forgot the WHERE
        Thread.sleep(500);
        System.out.println("accident:  the shop has " + orders(shop) + " orders, the replica has " + orders(replica));

        String wal = one(shop, "SELECT pg_walfile_name(pg_switch_wal())");
        while (!Files.exists(archive.resolve(wal))) Thread.sleep(100);
        Files.createFile(home.resolve("nightly/recovery.signal"));                 // this empty file means: recover first
        var back = start("nightly", PORTS[2], Map.of("archive_mode", "off", "restore_command", "cp " + archive + "/%f %p",
                "recovery_target_time", good, "recovery_target_action", "promote"));
        while (one(back, "SELECT pg_is_in_recovery()").equals("t")) Thread.sleep(100);
        System.out.println("restored:  the new server has " + orders(back) + " orders");
        add(back, 1);
        System.out.println("and it takes new orders again: " + orders(back));
    }

    public static void main(String[] args) throws Exception {
        var everybody = PosixFilePermissions.fromString("rwxrwxrwx");
        home = Files.createTempDirectory(Path.of("/tmp"), "pitr-");
        Files.setPosixFilePermissions(home, everybody);
        archive = Files.createDirectory(home.resolve("archive"));
        Files.setPosixFilePermissions(archive, everybody);
        try {
            story();
        } finally {
            for (var db : OPEN) db.close();
            for (String name : List.of("shop", "replica", "nightly")) {
                try {
                    tool("pg_ctl", "-D", home + "/" + name, "-m", "immediate", "stop");
                } catch (IOException e) {
                    // it was not running
                }
            }
            try (var files = Files.walk(home)) {
                files.sorted(Comparator.reverseOrder()).map(Path::toFile).forEach(File::delete);
            }
        }
    }
}
