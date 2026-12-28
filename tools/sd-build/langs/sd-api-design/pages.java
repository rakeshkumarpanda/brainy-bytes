//@note The driver gives a time as OffsetDateTime, which keeps every digit that Postgres has stored. The cursor is packed with Base64.getUrlEncoder, whose letters are safe in a web address.
//@varies The text inside the cursor is written a little differently here, so its packed letters are others than in the Python version. It carries the same time and the same number.
// Two ways to turn pages over the same 200,000 orders in a real Postgres.
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonParser;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.Base64;
import java.util.HashSet;
import java.util.List;

public class Main {
    record Row(long id, OffsetDateTime placed) {}

    record Page(List<Long> ids, String next) {}

    static final String OFFSET = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT ? OFFSET ?";
    static final String FIRST = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT ?";
    //@ The pair comparison jumps to the right place in the index.
    static final String AFTER = "SELECT id, placed FROM orders WHERE (placed, id) < (?, ?) ORDER BY placed DESC, id DESC LIMIT ?";
    static Connection db;

    static List<Row> query(String sql, Object... args) throws SQLException {
        try (var ask = db.prepareStatement(sql)) {
            for (int i = 0; i < args.length; i++) ask.setObject(i + 1, args[i]);
            List<Row> rows = new ArrayList<>();
            var answer = ask.executeQuery();
            while (answer.next()) rows.add(new Row(answer.getLong("id"), answer.getObject("placed", OffsetDateTime.class)));
            return rows;
        }
    }

    static List<Long> ids(List<Row> rows) {
        return rows.stream().map(Row::id).toList();
    }

    //@ We count blocks and not milliseconds, since blocks are the same on every computer.
    static int blocks(String sql, Object... args) throws SQLException {        // pages of 8 kB that Postgres had to look at
        try (var ask = db.prepareStatement("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql)) {
            for (int i = 0; i < args.length; i++) ask.setObject(i + 1, args[i]);
            var answer = ask.executeQuery();
            answer.next();
            var plan = JsonParser.parseString(answer.getString(1)).getAsJsonArray().get(0).getAsJsonObject().getAsJsonObject("Plan");
            return plan.get("Shared Hit Blocks").getAsInt() + plan.get("Shared Read Blocks").getAsInt();
        }
    }

    //@ The cursor is packed, so that nobody is tempted to build one by hand.
    static String encode(Row row) {                                             // the cursor: where the last page stopped
        String text = new Gson().toJson(List.of(row.placed().toString(), row.id()));
        return Base64.getUrlEncoder().encodeToString(text.getBytes());
    }

    static String decode(String cursor) {
        return new String(Base64.getUrlDecoder().decode(cursor));
    }

    static Page page(int size, String cursor) throws SQLException {
        List<Row> rows;
        if (cursor == null) {
            rows = query(FIRST, size + 1);
        } else {
            JsonArray last = JsonParser.parseString(decode(cursor)).getAsJsonArray();
            rows = query(AFTER, OffsetDateTime.parse(last.get(0).getAsString()), last.get(1).getAsLong(), size + 1);
        }
        //@ Fetch one row too many. If it is there, a next page exists.
        if (rows.size() <= size) return new Page(ids(rows), null);
        rows = rows.subList(0, size);
        return new Page(ids(rows), encode(rows.getLast()));
    }

    public static void main(String[] args) throws SQLException {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        var setup = db.createStatement();
        setup.execute("CREATE TABLE orders (id bigint PRIMARY KEY, placed timestamptz NOT NULL, cups int NOT NULL)");
        setup.execute("""
                INSERT INTO orders SELECT g, timestamptz '2026-01-01' + (g / 3) * interval '1 second', g % 9 + 1
                FROM generate_series(1, 200000) g""");                          // three orders share each second
        //@ The index has the same order as the list, including the number that breaks ties.
        setup.execute("CREATE INDEX newest ON orders (placed DESC, id DESC)");
        setup.execute("VACUUM ANALYZE orders");

        System.out.println("blocks read for a page of 20 orders");
        for (int deep : new int[] {0, 1000, 10_000, 100_000}) {
            Row row = query(OFFSET, 1, deep).getFirst();
            System.out.printf("  after %,7d orders: offset %,5d   cursor %3d%n", deep, blocks(OFFSET, 20, deep), blocks(AFTER, row.placed(), row.id(), 20));
        }

        System.out.println("a reader turns the page while 2 new orders arrive");
        List<Long> first = ids(query(OFFSET, 4, 0));
        Page page = page(4, null);
        setup.execute("INSERT INTO orders VALUES (200001, '2026-02-01', 1), (200002, '2026-02-01', 1)");
        System.out.println("  offset: page 1 " + first + "  page 2 " + ids(query(OFFSET, 4, 4)));
        System.out.println("  cursor: page 1 " + page.ids() + "  page 2 " + page(4, page.next()).ids());
        System.out.println("  the cursor looks like " + page.next());
        System.out.println("  and means             " + decode(page.next()));

        List<Long> seen = new ArrayList<>();
        int pages = 0;
        String cursor = null;
        do {
            Page next = page(5000, cursor);
            seen.addAll(next.ids());
            pages++;
            cursor = next.next();
        } while (cursor != null);
        boolean once = seen.size() == 200_002 && new HashSet<>(seen).size() == seen.size();
        System.out.printf("walked %d pages, %,d orders, each once: %s%n", pages, seen.size(), once);
        db.close();
    }
}
