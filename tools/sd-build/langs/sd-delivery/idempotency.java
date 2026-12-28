//@note The database work is one transaction. After setAutoCommit(false) every statement belongs to it, and commit saves them together. The server is the small web server of the JDK, and it gives each request a virtual thread.
// A payment server that can be asked twice. The client loses an answer, clicks twice and makes mistakes.
import com.google.gson.Gson;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.time.Duration;
import java.util.HexFormat;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;

public class Main {
    record Order(int rupees) {}
    record Payment(int payment) {}
    record Answer(int status, String body) {}

    static final String DSN = System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres");
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final Gson JSON = new Gson();
    static final HttpClient client = HttpClient.newHttpClient();

    static Answer pay(String key, byte[] raw) throws SQLException, GeneralSecurityException {
        //@ The same content gives the same hash.
        String fingerprint = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(raw));
        try (Connection conn = DriverManager.getConnection(DSN)) {
            //@ Everything from here to commit is saved together or not at all. Closing without a commit takes it back.
            conn.setAutoCommit(false);
            Answer answer = claim(conn, key, fingerprint) ? work(conn, key, raw) : before(conn, key, fingerprint);
            conn.commit();
            return answer;
        }
    }

    static boolean claim(Connection conn, String key, String fingerprint) throws SQLException {
        try (var claim = conn.prepareStatement("INSERT INTO idempotency VALUES (?, ?) ON CONFLICT DO NOTHING")) {
            claim.setString(1, key);
            claim.setString(2, fingerprint);
            //@ Claim the key. If another transaction holds the same key, this line waits for it.
            return claim.executeUpdate() == 1;
        }
    }

    /** Somebody was here before. Compare and send the stored answer. */
    static Answer before(Connection conn, String key, String fingerprint) throws SQLException {
        try (var find = conn.prepareStatement("SELECT fingerprint, status, body FROM idempotency WHERE key = ?")) {
            find.setString(1, key);
            try (var row = find.executeQuery()) {
                row.next();
                if (row.getString("fingerprint").equals(fingerprint)) return new Answer(row.getInt("status"), row.getString("body"));
                return new Answer(422, "{\"error\": \"key was used for another request\"}");
            }
        }
    }

    static Answer work(Connection conn, String key, byte[] raw) throws SQLException {
        int number;
        try (var insert = conn.prepareStatement("INSERT INTO payment (rupees) VALUES (?) RETURNING id")) {
            insert.setInt(1, JSON.fromJson(new String(raw), Order.class).rupees());
            try (var row = insert.executeQuery()) {
                row.next();
                number = row.getInt("id");
            }
        }
        Answer answer = new Answer(201, JSON.toJson(new Payment(number)));
        //@ The answer is saved in the same transaction as the payment.
        try (var save = conn.prepareStatement("UPDATE idempotency SET status = ?, body = ? WHERE key = ?")) {
            save.setInt(1, answer.status());
            save.setString(2, answer.body());
            save.setString(3, key);
            save.executeUpdate();
        }
        return answer;
    }

    static void shop(HttpExchange exchange) throws IOException {
        try (exchange) {
            byte[] raw = exchange.getRequestBody().readAllBytes();
            String key = exchange.getRequestHeaders().getFirst("Idempotency-Key");
            Answer answer = key != null ? pay(key, raw) : new Answer(400, "{\"error\": \"Idempotency-Key is missing\"}");
            //@ The bad phone line. Closing the exchange without an answer cuts the connection.
            if (exchange.getRequestHeaders().containsKey("X-Lose-Answer")) return;
            exchange.sendResponseHeaders(answer.status(), answer.body().length());
            exchange.getResponseBody().write(answer.body().getBytes());
        } catch (SQLException | GeneralSecurityException e) {
            throw new IOException(e);
        }
    }

    static String ask(int rupees, UUID key, boolean lose) {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/payments"))
            .timeout(Duration.ofSeconds(5))
            .POST(BodyPublishers.ofString(JSON.toJson(new Order(rupees))));
        if (key != null) request.header("Idempotency-Key", key.toString());
        if (lose) request.header("X-Lose-Answer", "yes");
        try {
            var answer = client.send(request.build(), BodyHandlers.ofString());
            return answer.statusCode() + " " + answer.body();
        } catch (IOException | InterruptedException e) {
            return "no answer";
        }
    }

    static String count(Connection db) throws SQLException {
        try (var statement = db.createStatement(); var row = statement.executeQuery("SELECT count(*) FROM payment")) {
            row.next();
            return "  payments: " + row.getInt(1);
        }
    }

    public static void main(String[] args) throws Exception {
        try (Connection db = DriverManager.getConnection(DSN); var setup = db.createStatement()) {
            setup.execute("CREATE TABLE payment (id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, rupees int)");
            //@ The primary key is what makes the claim safe.
            setup.execute("CREATE TABLE idempotency (key text PRIMARY KEY, fingerprint text, status int, body text)");
            var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
            server.createContext("/payments", Main::shop);
            server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
            server.start();

            //@ One key for one wish. The second try uses it again.
            UUID first = UUID.randomUUID();                       // made once, before the first try
            System.out.println("first try:         " + ask(500, first, true));
            System.out.println("second try:        " + ask(500, first, false) + count(db));

            UUID key = UUID.randomUUID();
            Set<String> answers = ConcurrentHashMap.newKeySet();
            //@ Five threads at the same time with the same key. The end of the block waits for all of them.
            try (var clicks = Executors.newVirtualThreadPerTaskExecutor()) {
                for (int i = 0; i < 5; i++) clicks.execute(() -> answers.add(ask(800, key, false)));
            }
            System.out.println("five at once:      " + answers + count(db));
            System.out.println("same key, 900:     " + ask(900, key, false));
            System.out.println("no key:            " + ask(100, null, false));
            System.out.println("a new key, again 800: " + ask(800, UUID.randomUUID(), false) + count(db));
            server.stop(0);
        }
    }
}
