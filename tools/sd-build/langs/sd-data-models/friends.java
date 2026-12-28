//@note The database does the walking, so the query is the same text in every language. Java only sets the number of hops and reads the plan.
// Friends of friends in Postgres: a table of edges and a query that calls itself.
import com.google.gson.JsonParser;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;

public class Main {
    static final int PEOPLE = 100000, FRIENDS = 20;
    static final String QUERY = """
            WITH RECURSIVE reach (person, hops) AS (
                //@ The first round: person 1 with zero hops.
                SELECT 1::bigint, 0
              //@ UNION, and not UNION ALL, removes repeated rows.
              UNION                                     -- UNION drops duplicates, so a pair is followed once
                //@ One hop: the friends of everybody who was found in the round before.
                SELECT k.b, r.hops + 1 FROM reach r JOIN knows k ON k.a = r.person WHERE r.hops < %d
            )
            SELECT count(DISTINCT person) - 1 FROM reach""";

    static String one(Statement db, String sql) throws SQLException {
        try (var rows = db.executeQuery(sql)) {
            rows.next();
            return rows.getString(1);
        }
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var connection = DriverManager.getConnection(url); var db = connection.createStatement()) {
            //@ The key is an index at the same time. It is sorted by a, so all friends of one person are neighbours.
            db.execute("CREATE TABLE knows (a bigint, b bigint, PRIMARY KEY (a, b))");
            // everybody gets 20 friends, spread over the whole network by a simple formula
            db.execute("""
                INSERT INTO knows SELECT p, (p * 31 + k * 7919 + p * k) %% %d + 1
                //@ If the formula produces the same friendship twice, the second one is ignored.
                FROM generate_series(1, %d) p, generate_series(1, %d) k ON CONFLICT DO NOTHING""".formatted(PEOPLE, PEOPLE, FRIENDS));
            db.execute("VACUUM ANALYZE knows");

            for (int depth = 1; depth <= 4; depth++) {
                String query = QUERY.formatted(depth);
                String text = one(db, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query);
                var plan = JsonParser.parseString(text).getAsJsonArray().get(0).getAsJsonObject().getAsJsonObject("Plan");
                int pages = plan.get("Shared Hit Blocks").getAsInt() + plan.get("Shared Read Blocks").getAsInt();
                System.out.printf("up to %d hops: %,7d people reached, %,9d page reads%n", depth, Long.parseLong(one(db, query)), pages);
            }
        }
    }
}
