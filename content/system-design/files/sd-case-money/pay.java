// 8.7 Design payments, a wallet and a stock exchange
// Program "pay" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of org.postgresql:postgresql and com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" pay.java (Java 21 or newer).

// One payment, a server that dies at the worst moment, and a customer who presses again. Real HTTP, real Postgres.
import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.InputStreamReader;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.HexFormat;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final Gson GSON = new Gson();
    static final HttpClient HTTP = HttpClient.newHttpClient();
    static Connection db;

    record Charge(String ref, long amount) {}

    static class Bank {                                        // another company. It remembers keys too
        static final Map<String, Charge> done = new ConcurrentHashMap<>();

        static synchronized void charge(HttpExchange exchange) throws IOException {
            var body = GSON.fromJson(new InputStreamReader(exchange.getRequestBody(), StandardCharsets.UTF_8), JsonObject.class);
            String key = exchange.getRequestHeaders().getFirst("Idempotency-Key");
            if (key == null) key = "no key " + done.size();
            done.putIfAbsent(key, new Charge("ref-" + (done.size() + 1), body.get("amount").getAsLong()));
            byte[] answer = GSON.toJson(Map.of("ref", done.get(key).ref())).getBytes(StandardCharsets.UTF_8);
            exchange.sendResponseHeaders(200, answer.length);
            exchange.getResponseBody().write(answer);
            exchange.close();
        }

        static double taken() {
            return done.values().stream().mapToLong(Charge::amount).sum() / 100.0;
        }
    }

    static String bank(long amount, String key) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/charge"))
                .POST(BodyPublishers.ofString(GSON.toJson(Map.of("amount", amount))));
        if (key != null) request.header("Idempotency-Key", key);
        String answer = HTTP.send(request.build(), BodyHandlers.ofString()).body();
        return GSON.fromJson(answer, JsonObject.class).get("ref").getAsString();
    }

    static class Crash extends Exception {
        Crash() { super("the server died after the bank had said yes"); }
    }

    record Answer(int status, String text) {
        @Override public String toString() { return status + " " + text; }
    }

    interface Way {
        Answer pay(boolean crash) throws Exception;
    }

    static int run(String sql, Object... values) throws SQLException {
        try (var s = db.prepareStatement(sql)) {
            for (int i = 0; i < values.length; i++) s.setObject(i + 1, values[i]);
            return s.executeUpdate();
        }
    }

    static Answer careless(long amount, boolean crash) throws Exception {
        String ref = bank(amount, null);
        if (crash) throw new Crash();
        return new Answer(200, ref);
    }

    static Answer careful(String key, long amount, boolean crash) throws Exception {
        byte[] hash = MessageDigest.getInstance("SHA-256").digest(String.valueOf(amount).getBytes(StandardCharsets.UTF_8));
        String body = HexFormat.of().formatHex(hash, 0, 6);
        run("INSERT INTO payment VALUES (?, ?, 'started') ON CONFLICT DO NOTHING", key, body);      // 1. write the intention
        try (var look = db.prepareStatement("SELECT body, state, bank_ref FROM payment WHERE key = ?")) {
            look.setString(1, key);
            var old = look.executeQuery();
            old.next();
            if (!old.getString("body").equals(body)) return new Answer(422, "this key belongs to another request");
            if (old.getString("state").equals("done")) return new Answer(200, old.getString("bank_ref") + " (the stored answer)");
        }
        String ref = bank(amount, key);                        // 2. ask the bank, with the same key every time
        if (crash) throw new Crash();
        db.setAutoCommit(false);                               // 3. result and entries together
        try {
            int won = run("UPDATE payment SET state = 'done', bank_ref = ? WHERE key = ? AND state = 'started'", ref, key);
            if (won == 1) run("INSERT INTO entry VALUES (?, 'customer', ?), (?, 'shop', ?)", key, -amount, key, amount);
            db.commit();
        } catch (SQLException e) {
            db.rollback();
            throw e;
        } finally {
            db.setAutoCommit(true);
        }
        return new Answer(200, ref);
    }

    static void press(int times, Way way) throws Exception {
        for (int n = 1; n <= times; n++) {
            try {
                System.out.println("  press " + n + ": " + way.pay(n == 1));
            } catch (Crash e) {
                System.out.println("  press " + n + ": no answer, " + e.getMessage());
            }
        }
    }

    public static void main(String[] args) throws Exception {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        run("CREATE TABLE payment (key text PRIMARY KEY, body text NOT NULL, state text NOT NULL, bank_ref text)");
        run("CREATE TABLE entry (key text NOT NULL, account text NOT NULL, amount bigint NOT NULL)");
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/charge", Bank::charge);
        server.start();

        System.out.println("without a key");
        press(2, crash -> careless(45_000, crash));
        System.out.println("  the bank took " + Bank.taken());

        Bank.done.clear();
        System.out.println("with a key");
        press(3, crash -> careful("k-5f0c", 45_000, crash));
        try (var s = db.createStatement(); var row = s.executeQuery("SELECT count(*) FROM entry")) {
            row.next();
            System.out.println("  the bank took " + Bank.taken() + "   entries in our ledger: " + row.getInt(1));
        }
        System.out.println("  same key, other amount: " + careful("k-5f0c", 99_000, false));
        server.stop(0);
        db.close();
    }
}
