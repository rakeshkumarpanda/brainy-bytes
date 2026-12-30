// 3.1 Database basics for design
// Program "wrong_guess" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" wrong_guess.java (Java 21 or newer).

// The planner chooses by estimates. We give it old statistics, look at its guess, then refresh them.
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.sql.DriverManager;
import java.sql.SQLException;

public class Main {
    static final String QUERY = "SELECT count(c.name) FROM job j JOIN customer c ON c.id = j.customer_id WHERE j.state = 'waiting'";

    static int number(JsonObject step, String field) {
        return step.get(field).getAsInt();
    }

    static void walk(JsonObject step, int depth) {
        int pages = number(step, "Shared Hit Blocks") + number(step, "Shared Read Blocks");
        String name = step.get("Node Type").getAsString();
        if (step.has("Relation Name")) name += " on " + step.get("Relation Name").getAsString();
        if (depth > 0) {
            System.out.printf("  %s guessed %,6d rows, got %,6d, pages %,7d%n", String.format("%-34s", "  ".repeat(depth) + name),
                    number(step, "Plan Rows"), number(step, "Actual Rows") * number(step, "Actual Loops"), pages);
        }
        if (step.has("Plans")) {
            for (var child : step.getAsJsonArray("Plans")) walk(child.getAsJsonObject(), depth + 1);
        }
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var connection = DriverManager.getConnection(url); var db = connection.createStatement()) {
            db.execute("SET max_parallel_workers_per_gather = 0");
            db.execute("CREATE TABLE customer (id bigint PRIMARY KEY, name text)");
            db.execute("INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 50000) AS n");
            db.execute("CREATE TABLE job (id bigint PRIMARY KEY, customer_id bigint, state text) WITH (autovacuum_enabled = false)");
            db.execute("CREATE INDEX job_state ON job (state)");
            db.execute("INSERT INTO job SELECT n, n % 50000 + 1, 'done' FROM generate_series(1, 200000) AS n");
            db.execute("ANALYZE customer");
            db.execute("ANALYZE job");                                   // statistics: every job is done
            db.execute("UPDATE job SET state = 'waiting' WHERE id <= 60000");      // then the world changes

            for (String label : new String[] {"old statistics", "after ANALYZE job"}) {
                System.out.println(label);
                try (var rows = db.executeQuery("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + QUERY)) {
                    rows.next();
                    var answer = JsonParser.parseString(rows.getString(1)).getAsJsonArray().get(0).getAsJsonObject();
                    walk(answer.getAsJsonObject("Plan"), 0);
                }
                db.execute("ANALYZE job");
            }
        }
    }
}
