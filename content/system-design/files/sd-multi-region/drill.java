// 7.5 Several regions and disaster recovery
// Program "drill" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" drill.java (Java 21 or newer).

// Three backups lie in the cupboard, and all three files exist. Only one of them can save the shop.
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final String ROOM = URL.replaceFirst("/\\w+\\?", "/drill_room?");
    static Path folder;
    static Connection db;

    /** Runs a program. Returns the last line of its complaint, or null if all went well. */
    static String complaint(List<String> command) throws IOException, InterruptedException {
        var process = new ProcessBuilder(command).redirectErrorStream(true).start();
        var said = process.inputReader().lines().toList();
        return process.waitFor() == 0 ? null : said.getLast().replaceFirst(".*error: ", "");
    }

    static String withoutJdbc(String url) {
        return url.substring("jdbc:".length());
    }

    static Path dump(String name, String... options) throws IOException, InterruptedException {
        Path path = folder.resolve(name + ".dump");
        var command = new ArrayList<>(List.of("pg_dump", "-Fc", "-d", withoutJdbc(URL), "-f", path.toString()));
        command.addAll(List.of(options));
        String problem = complaint(command);
        if (problem != null) throw new IOException("pg_dump: " + problem);
        return path;
    }

    static void execute(String sql) throws SQLException {
        try (var statement = db.createStatement()) {
            statement.execute(sql);
        }
    }

    static String one(Connection where, String sql) throws SQLException {
        try (var statement = where.createStatement(); var row = statement.executeQuery(sql)) {
            row.next();
            return row.getString(1);
        }
    }

    /** Restore into an empty database, then ask it questions. */
    static String drill(Path path) throws IOException, InterruptedException, SQLException {
        execute("CREATE DATABASE drill_room");
        try {
            String problem = complaint(List.of("pg_restore", "--exit-on-error", "-d", withoutJdbc(ROOM), path.toString()));
            if (problem != null) return "FAIL  pg_restore: " + problem;
            try (var room = DriverManager.getConnection(ROOM)) {
                for (String table : List.of("customer", "orders")) {
                    if (one(room, "SELECT to_regclass('" + table + "')") == null) return "FAIL  the table " + table + " is missing";
                    int want = Integer.parseInt(one(db, "SELECT count(*) FROM " + table));
                    int have = Integer.parseInt(one(room, "SELECT count(*) FROM " + table));
                    if (have < want * 0.95) return "FAIL  " + table + ": " + have + " of " + want + " rows";
                }
                return one(room, "SELECT 'PASS  ' || count(*) || ' orders worth ' || sum(cents) || ' cents' FROM orders");
            }
        } finally {
            execute("DROP DATABASE drill_room WITH (FORCE)");
        }
    }

    public static void main(String[] args) throws Exception {
        folder = Files.createTempDirectory("drill-");
        db = DriverManager.getConnection(URL);
        execute("CREATE TABLE customer (id int PRIMARY KEY, name text)");
        execute("CREATE TABLE orders (id int PRIMARY KEY, customer int REFERENCES customer, cents int)");
        execute("INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 500) n");
        execute("INSERT INTO orders SELECT n, 1 + n % 500, n % 900 FROM generate_series(1, 20000) n");

        var files = List.of(dump("good"), dump("broken"), dump("partial", "--table=customer"));      // the last one forgets a table
        try (var file = new RandomAccessFile(files.get(1).toFile(), "rw")) {
            file.setLength(file.length() * 6 / 10);                  // the disk was full, or the network broke off
        }
        for (var path : files) {
            String size = Files.size(path) > 0 ? "yes" : "no";
            System.out.printf("%-13s exists: yes   not empty: %s   drill: %s%n", path.getFileName(), size, drill(path));
            Files.delete(path);
        }
        Files.delete(folder);
        db.close();
    }
}
