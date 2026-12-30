// 3.2 Choosing a data model
// Program "one_document" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" one_document.java (Java 21 or newer).

// The same profile stored as rows in four tables and as one JSON document. We count pages and compare a change.
import com.google.gson.JsonParser;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.LinkedHashMap;
import java.util.Map;

public class Main {
    static final int PEOPLE = 20000;
    static Statement db;

    static String one(String sql) throws SQLException {
        try (var rows = db.executeQuery(sql)) {
            rows.next();
            return rows.getString(1);
        }
    }

    static int pages(String sql) throws SQLException {
        String text = one("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql);
        var top = JsonParser.parseString(text).getAsJsonArray().get(0).getAsJsonObject().getAsJsonObject("Plan");
        return top.get("Shared Hit Blocks").getAsInt() + top.get("Shared Read Blocks").getAsInt();
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var connection = DriverManager.getConnection(url)) {
            db = connection.createStatement();
            Map<String, Integer> parts = new LinkedHashMap<>();
            parts.put("job", 5);
            parts.put("school", 2);
            parts.put("link", 3);

            db.execute("CREATE TABLE person (id bigint PRIMARY KEY, name text)");
            db.execute("INSERT INTO person SELECT n, 'person ' || n FROM generate_series(1, " + PEOPLE + ") n");
            for (var part : parts.entrySet()) {
                String table = part.getKey();
                db.execute("CREATE TABLE " + table + " (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, person_id bigint, label text)");
                // written in the order of time, so the rows of one person end up in different pages
                db.execute("""
                    INSERT INTO %s (person_id, label) SELECT p, '%s ' || k || ' at company ' || p %% 100
                    FROM generate_series(1, %d) k, generate_series(1, %d) p""".formatted(table, table, part.getValue(), PEOPLE));
                db.execute("CREATE INDEX ON " + table + " (person_id)");
            }
            db.execute("CREATE TABLE profile (id bigint PRIMARY KEY, doc jsonb)");
            db.execute("""
                INSERT INTO profile SELECT p.id, jsonb_build_object('name', p.name,
                    'jobs',    (SELECT jsonb_agg(label) FROM job    WHERE person_id = p.id),
                    'schools', (SELECT jsonb_agg(label) FROM school WHERE person_id = p.id),
                    'links',   (SELECT jsonb_agg(label) FROM link   WHERE person_id = p.id)) FROM person p""");
            db.execute("VACUUM ANALYZE");

            int who = 777;
            int tables = pages("SELECT * FROM person WHERE id = " + who);
            for (String part : parts.keySet()) tables += pages("SELECT label FROM " + part + " WHERE person_id = " + who);
            System.out.println("whole profile from 4 tables:  " + tables + " pages");
            System.out.println("whole profile as a document:  " + pages("SELECT doc FROM profile WHERE id = " + who) + " pages");
            System.out.println("the document: " + one("SELECT doc FROM profile WHERE id = " + who).substring(0, 88) + " ...");

            db.execute("CREATE TABLE company (id bigint PRIMARY KEY, name text)");
            db.execute("INSERT INTO company VALUES (77, 'company 77')");
            int a = db.executeUpdate("UPDATE company SET name = 'Lotus Labs' WHERE id = 77");
            int b = db.executeUpdate("""
                UPDATE profile SET doc = replace(doc::text, 'company 77"', 'Lotus Labs"')::jsonb
                WHERE doc::text LIKE '%company 77"%'""");
            System.out.println("rename one company: " + a + " row in a company table, " + b
                    + " documents when the name is copied into each profile");
        }
    }
}
