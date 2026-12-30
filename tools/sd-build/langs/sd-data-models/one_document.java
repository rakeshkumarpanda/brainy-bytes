//@note Postgres builds the documents itself, so Java only reads them. Without a mapping library a column of the type jsonb arrives as text.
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
        //@ We count the pages that the query touched, as in the last chapter.
        String text = one("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql);
        var top = JsonParser.parseString(text).getAsJsonArray().get(0).getAsJsonObject().getAsJsonObject("Plan");
        return top.get("Shared Hit Blocks").getAsInt() + top.get("Shared Read Blocks").getAsInt();
    }

    public static void main(String[] args) throws SQLException {
        String url = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
        try (var connection = DriverManager.getConnection(url)) {
            db = connection.createStatement();
            //@ Five jobs, two schools and three links for each person.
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
                //@ The foreign keys have an index, so the comparison is fair.
                db.execute("CREATE INDEX ON " + table + " (person_id)");
            }
            db.execute("CREATE TABLE profile (id bigint PRIMARY KEY, doc jsonb)");
            //@ The same facts, put together into one JSON document for each person.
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
            //@ With a table of companies the name stands in one row.
            int a = db.executeUpdate("UPDATE company SET name = 'Lotus Labs' WHERE id = 77");
            //@ In the documents every copy has to be found and rewritten.
            int b = db.executeUpdate("""
                UPDATE profile SET doc = replace(doc::text, 'company 77"', 'Lotus Labs"')::jsonb
                WHERE doc::text LIKE '%company 77"%'""");
            System.out.println("rename one company: " + a + " row in a company table, " + b
                    + " documents when the name is copied into each profile");
        }
    }
}
