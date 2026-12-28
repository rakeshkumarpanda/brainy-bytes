// 8.5 Design nearby search and ride hailing
// Program "offer" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" offer.java (Java 21 or newer).

// Twenty riders want a car in the same second. Two ways to give out drivers, on a real Postgres.
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static Connection db;

    interface Way {
        int driverFor(Connection con, int rider) throws Exception;
    }

    static int run(String sql) throws SQLException {
        try (var s = db.createStatement()) {
            return s.executeUpdate(sql);
        }
    }

    static int lookThenWrite(Connection con, int rider) throws Exception {
        try (var look = con.createStatement(); var write = con.prepareStatement("UPDATE driver SET state = 'offered', rider = ? WHERE id = ?")) {
            var row = look.executeQuery("SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1");
            row.next();
            int id = row.getInt("id");
            Thread.sleep(50);                                   // the app thinks for a moment
            write.setInt(1, rider);
            write.setInt(2, id);
            write.executeUpdate();
            return id;
        }
    }

    static int claim(Connection con, int rider) throws SQLException {
        try (var take = con.prepareStatement("""
                UPDATE driver SET state = 'offered', rider = ?
                WHERE id = (SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1 FOR UPDATE SKIP LOCKED)
                RETURNING id""")) {
            take.setInt(1, rider);
            var row = take.executeQuery();
            row.next();
            return row.getInt("id");
        }
    }

    static void rush(String name, Way way) throws Exception {
        run("TRUNCATE driver");
        run("INSERT INTO driver SELECT n, n * 0.1, 'free' FROM generate_series(1, 30) n");
        var together = new CyclicBarrier(20);
        List<Future<Integer>> got = new ArrayList<>();
        try (var people = Executors.newFixedThreadPool(20)) {
            for (int n = 1; n <= 20; n++) {
                int rider = n;
                got.add(people.submit(() -> {
                    try (var con = DriverManager.getConnection(URL)) {
                        together.await();
                        return way.driverFor(con, rider);
                    }
                }));
            }
        }
        Map<Integer, Integer> promises = new HashMap<>();       // driver -> how often he was promised
        for (var one : got) promises.merge(one.get(), 1, Integer::sum);
        System.out.printf("%-16s 20 riders were promised %d different drivers, the busiest got %d promises%n", name, promises.size(), Collections.max(promises.values()));
    }

    public static void main(String[] args) throws Exception {
        db = DriverManager.getConnection(URL);
        run("CREATE TABLE driver (id int PRIMARY KEY, km float8, state text NOT NULL, rider int)");
        rush("lookThenWrite", Main::lookThenWrite);
        rush("claim", Main::claim);
        String accept = "UPDATE driver SET state = 'on trip' WHERE id = 1 AND state = 'offered'";
        System.out.println("driver 1 accepts: " + run(accept) + " row changed. The phone sends it again: " + run(accept) + " rows changed");
        db.close();
    }
}
