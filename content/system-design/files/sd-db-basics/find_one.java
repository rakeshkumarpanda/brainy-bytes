// 3.1 Database basics for design
// Program "find_one" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" find_one.java (Java 21 or newer).

// Find one customer among a million, first without an index on the email, then with one.
import com.google.gson.JsonParser;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;

public class Main {
    record Step(String name, int pages) {}

    static final String QUERY = "SELECT * FROM customer WHERE email = 'user777777@shop.example'";
    static Statement db;

    static String one(String sql) throws SQLException {
        try (var rows = db.executeQuery(sql)) {
            rows.next();
            return rows.getString(1);
        }
    }

    static Step pagesRead(String sql) throws SQLException {
        String text = one("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql);
        var plan = JsonParser.parseString(text).getAsJsonArray().get(0).getAsJsonObject().getAsJsonObject("Plan");
        int pages = plan.get("Shared Hit Blocks").getAsInt() + plan.get("Shared Read Blocks").getAsInt();
        return new Step(plan.get("Node Type").getAsString(), pages);
    }

    static long tablePages(String name) throws SQLException {
        return Long.parseLong(one("SELECT pg_relation_size('" + name + "') / 8192"));
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var connection = DriverManager.getConnection(url)) {
            db = connection.createStatement();
            db.execute("SET max_parallel_workers_per_gather = 0");       // one worker, so the plan is easy to read
            db.execute("CREATE TABLE customer (id bigint PRIMARY KEY, email text NOT NULL, city text NOT NULL)");
            db.execute("""
                INSERT INTO customer
                SELECT n, 'user' || n || '@shop.example', 'city ' || n % 500 FROM generate_series(1, 1000000) AS n""");
            db.execute("VACUUM ANALYZE customer");

            System.out.printf("the table has 1,000,000 rows in %,d pages of 8 KB%n", tablePages("customer"));
            Step scan = pagesRead(QUERY);
            System.out.printf("without an index:  %s, %,d pages read%n", scan.name(), scan.pages());

            db.execute("CREATE UNIQUE INDEX customer_email ON customer (email)");
            Step lookup = pagesRead(QUERY);
            System.out.printf("with an index:     %s, %,d pages read%n", lookup.name(), lookup.pages());

            db.execute("CREATE EXTENSION pageinspect");                  // lets us look inside the index
            int level = Integer.parseInt(one("SELECT level FROM bt_metap('customer_email')"));
            System.out.printf("the index has %,d pages in %d levels%n", tablePages("customer_email"), level + 1);
            System.out.println("entries in the root page: "
                    + one("SELECT count(*) FROM bt_metap('customer_email') AS meta, bt_page_items('customer_email', meta.root)"));
            for (String where : new String[] {"email LIKE '%777777%'", "upper(email) = 'USER777777@SHOP.EXAMPLE'"}) {
                System.out.println("cannot use it: " + where + " -> " + pagesRead("SELECT * FROM customer WHERE " + where).name());
            }
        }
    }
}
