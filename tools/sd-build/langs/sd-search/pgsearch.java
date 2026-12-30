//@note COPY is the quickest way to load many rows. The JDBC driver of Postgres offers it through the class CopyManager, which reads the rows as lines of text. Gson takes the plan apart.
//@varies The random texts of Java are others than those of Python, so the table can be a few pages larger or smaller. The number of pages with the index stays near 62.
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
            //@ Every thousandth product sells teapots, in the plural.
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
        //@ Pages found in memory plus pages asked from the disk.
        int pages = plan.get("Shared Hit Blocks").getAsInt() + plan.get("Shared Read Blocks").getAsInt();
        System.out.printf("%-28s rows %3d   pages read %5d   %s%n", title, plan.get("Actual Rows").getAsInt(), pages, deepest.get("Node Type").getAsString());
    }

    public static void main(String[] args) throws SQLException, IOException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (Connection connection = DriverManager.getConnection(url); Statement db = connection.createStatement()) {
            db.execute("CREATE TABLE product (id int PRIMARY KEY, text text)");
            connection.unwrap(PGConnection.class).getCopyAPI().copyIn("COPY product FROM STDIN", new StringReader(products()));
            //@ The words are computed by Postgres for each new or changed row. Nobody can forget it.
            db.execute("ALTER TABLE product ADD COLUMN words tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED");
            db.execute("VACUUM FULL ANALYZE product");

            db.execute("SET max_parallel_workers_per_gather = 0");
            //@ A plain search inside the text.
            explain(db, "LIKE '%teapot%'", "SELECT id FROM product WHERE text LIKE '%teapot%'");
            String match = "SELECT id FROM product WHERE words @@ to_tsquery('english', 'teapot')";
            explain(db, "word match, no index", match);
            //@ The inverted index.
            db.execute("CREATE INDEX product_words ON product USING gin (words)");
            db.execute("ANALYZE product");
            explain(db, "word match, inverted index", match);

            //@ What the English analyzer makes of a sentence.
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
