// 2.7 Search and typeahead
// Program "pgsearch" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" pgsearch.java (Java 21 or newer).

// 60,000 product texts in a real Postgres. How many pages of 8 KB must be read to find one word?
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.StringReader;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import org.postgresql.PGConnection;

public class Main {
    static final String[] FIRST = "lum tor vek san mil dra pon kel bri zug".split(" ");
    static final String[] SECOND = "a io en ur ix ola eth und ist ay".split(" ");

    static String products() {
        Random random = new Random(5);
        StringBuilder rows = new StringBuilder();
        for (int i = 0; i < 60_000; i++) {
            List<String> text = new ArrayList<>();
            for (int w = 0; w < 25; w++) text.add(FIRST[random.nextInt(10)] + SECOND[random.nextInt(10)]);
            if (i % 1000 == 7) text.add("teapots");             // 60 of them sell teapots
            rows.append(i).append('\t').append(String.join(" ", text)).append('\n');
        }
        return rows.toString();
    }

    static void explain(Statement db, String title, String query) throws SQLException {
        JsonObject plan;
        try (ResultSet row = db.executeQuery("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query)) {
            row.next();
            plan = JsonParser.parseString(row.getString(1)).getAsJsonArray().get(0).getAsJsonObject().getAsJsonObject("Plan");
        }
        JsonObject deepest = plan;                              // the step that finds the rows
        while (deepest.has("Plans")) deepest = deepest.getAsJsonArray("Plans").get(0).getAsJsonObject();
        int pages = plan.get("Shared Hit Blocks").getAsInt() + plan.get("Shared Read Blocks").getAsInt();
        System.out.printf("%-28s rows %3d   pages read %5d   %s%n", title, plan.get("Actual Rows").getAsInt(), pages, deepest.get("Node Type").getAsString());
    }

    public static void main(String[] args) throws SQLException, IOException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (Connection connection = DriverManager.getConnection(url); Statement db = connection.createStatement()) {
            db.execute("CREATE TABLE product (id int PRIMARY KEY, text text)");
            connection.unwrap(PGConnection.class).getCopyAPI().copyIn("COPY product FROM STDIN", new StringReader(products()));
            db.execute("ALTER TABLE product ADD COLUMN words tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED");
            db.execute("VACUUM FULL ANALYZE product");

            db.execute("SET max_parallel_workers_per_gather = 0");
            explain(db, "LIKE '%teapot%'", "SELECT id FROM product WHERE text LIKE '%teapot%'");
            String match = "SELECT id FROM product WHERE words @@ to_tsquery('english', 'teapot')";
            explain(db, "word match, no index", match);
            db.execute("CREATE INDEX product_words ON product USING gin (words)");
            db.execute("ANALYZE product");
            explain(db, "word match, inverted index", match);

            try (ResultSet row = db.executeQuery("SELECT to_tsvector('english', 'The runners were running past two Teapots')")) {
                row.next();
                System.out.println(row.getString(1));
            }
            try (ResultSet row = db.executeQuery("""
                    SELECT to_tsvector('english', 'red red red scarf') @@ to_tsquery('english', 'red & teapot'),
                           to_tsvector('english', 'a red teapot') @@ phraseto_tsquery('english', 'teapot red')""")) {
                row.next();
                System.out.println("(" + row.getBoolean(1) + ", " + row.getBoolean(2) + ")");
            }
        }
    }
}
