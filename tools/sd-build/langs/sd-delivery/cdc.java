//@note The programs initdb and pg_ctl are started with ProcessBuilder. The slot is read with ordinary SQL functions, so JDBC is enough.
// Reading the changes of a real Postgres out of its log, with a logical replication slot.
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

public class Main {
    static final String BIN = System.getenv().getOrDefault("SD_PG_BIN", "/usr/lib/postgresql/16/bin");
    static final String PORT = System.getenv().getOrDefault("SD_PG_PORTS", "5522").split(" ")[0];
    static final List<String> AS = System.getProperty("user.name").equals("root")
        ? List.of("runuser", "-u", "postgres", "--") : List.of();
    static Path home;
    static Connection db;

    static void tool(String name, String... args) throws IOException, InterruptedException {
        List<String> command = new ArrayList<>(AS);
        command.addAll(List.of(BIN + "/" + name, "-D", home + "/data"));
        command.addAll(List.of(args));
        var process = new ProcessBuilder(command).directory(new File("/tmp"))
            .redirectOutput(ProcessBuilder.Redirect.DISCARD).redirectError(ProcessBuilder.Redirect.INHERIT).start();
        if (process.waitFor() != 0) throw new IOException(name + " failed");
    }

    static void execute(Connection connection, String sql) throws SQLException {
        try (var statement = connection.createStatement()) {
            statement.execute(sql);
        }
    }

    /** The first column of all rows. */
    static List<String> column(String sql) throws SQLException {
        List<String> values = new ArrayList<>();
        try (var statement = db.createStatement(); var row = statement.executeQuery(sql)) {
            while (row.next()) values.add(row.getString(1));
        }
        return values;
    }

    /** peek only looks, get also moves the place of the slot */
    //@ peek leaves the bookmark where it is, get moves it.
    static List<String> changes(String how) throws SQLException {
        return column("SELECT data FROM pg_logical_slot_" + how + "_changes('search', NULL, NULL, 'include-xids', '0')").stream()
            .map(line -> line.replace("table public.", ""))
            .filter(line -> !line.equals("BEGIN") && !line.equals("COMMIT"))
            .toList();
    }

    static void shop(Connection other) throws SQLException {
        execute(db, "CREATE TABLE product (id int PRIMARY KEY, name text, rupees int)");
        //@ From here on the server remembers where this reader is.
        execute(db, "SELECT pg_create_logical_replication_slot('search', 'test_decoding')");

        other.setAutoCommit(false);
        //@ The insert of tea is written into the log before the one of rice.
        execute(other, "INSERT INTO product VALUES (1, 'tea', 40)");          // begins first, commits last
        execute(db, "INSERT INTO product VALUES (2, 'rice', 90)");
        other.commit();
        execute(db, "UPDATE product SET rupees = 42 WHERE id = 1");
        execute(other, "INSERT INTO product VALUES (3, 'gold', 9999)");
        //@ Gold must never appear.
        other.rollback();                                                     // never happened
        execute(db, "DELETE FROM product WHERE id = 2");
        System.out.println(String.join("\n", changes("peek")));

        System.out.println("crash before the place was saved, so again: " + changes("peek").size() + " changes");
        System.out.println("handled and saved: " + changes("get").size() + " changes, then: " + changes("get").size());

        //@ The distance between the end of the log and the oldest part that the slot still needs.
        String kept = "SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)::bigint / 1000000 FROM pg_replication_slots";
        System.out.println("log kept for the reader: " + column(kept).getFirst() + " MB");
        for (int step = 0; step < 3; step++) {                                // the reader is away, the shop is busy
            execute(db, "INSERT INTO product SELECT n, repeat('x', 200), 1 FROM generate_series(%d, %d) n"
                .formatted(step * 100_000 + 10, step * 100_000 + 100_009));
            //@ At a checkpoint the server tidies up old log files.
            execute(db, "CHECKPOINT");
            String state = column("SELECT wal_status FROM pg_replication_slots").getFirst();
            System.out.println("reader is away, kept: " + column(kept).getFirst() + " MB, state: " + state);
        }
        //@ Too late.
        changes("get");                                                       // the reader comes back
    }

    public static void main(String[] args) throws Exception {
        home = Files.createTempDirectory(Path.of("/tmp"), "pg-cdc-");
        Files.setPosixFilePermissions(home, PosixFilePermissions.fromString("rwxrwxrwx"));
        tool("initdb", "-U", "postgres", "-A", "trust");
        //@ The limit of patience. Without it, the server keeps the log until the disk is full.
        String settings = "-p " + PORT + " -k /tmp -c wal_level=logical -c max_slot_wal_keep_size=64MB";
        tool("pg_ctl", "-w", "-l", home + "/log", "-o", settings, "start");
        String link = "jdbc:postgresql://127.0.0.1:" + PORT + "/postgres?user=postgres";
        try (Connection first = DriverManager.getConnection(link); Connection other = DriverManager.getConnection(link)) {
            db = first;
            shop(other);
        } catch (SQLException e) {
            System.out.println("Postgres says: " + e.getMessage());
        } finally {
            tool("pg_ctl", "-m", "immediate", "stop");
            try (var files = Files.walk(home)) {
                files.sorted(Comparator.reverseOrder()).map(Path::toFile).forEach(File::delete);
            }
        }
    }
}
