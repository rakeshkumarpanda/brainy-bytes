//@note A record holds the page. It never changes, so a save puts a new record in the place of the old one. The word synchronized makes comparing and writing one step.
//@varies Gson writes the JSON without spaces, so the page has 755 bytes in place of 758, and the tags begin with 253c and 452f in place of 42e9 and 45f3. HttpClient shows only the number of a status.
// Version tags over real HTTP: they save bytes when we read, and they save work when two people write.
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
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

public class Main {
    record Page(String title, String text) {}

    record Answer(String tag, String body) {}

    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final Gson JSON = new Gson();
    static final HttpClient CLIENT = HttpClient.newHttpClient();
    static Page page = new Page("Opening hours", "Open from 9 to 5. ".repeat(40));

    static String tag() {                                               // a fingerprint of the content, in quotes
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(JSON.toJson(page).getBytes());
            //@ The tag is a fingerprint of the content. Equal content gives an equal tag.
            return '"' + HexFormat.of().formatHex(hash).substring(0, 10) + '"';
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                         // every Java has SHA-256
        }
    }

    static void answer(HttpExchange exchange, int status, String tag, String body) throws IOException {
        if (tag != null) exchange.getResponseHeaders().set("ETag", tag);
        exchange.sendResponseHeaders(status, body.isEmpty() ? -1 : body.length());
        exchange.getResponseBody().write(body.getBytes());
    }

    static void get(HttpExchange exchange) throws IOException {
        if (tag().equals(exchange.getRequestHeaders().getFirst("If-None-Match"))) {     // you have this version already
            //@ The client has this version, so no body is sent.
            answer(exchange, 304, tag(), "");
        } else {
            answer(exchange, 200, tag(), JSON.toJson(page));
        }
    }

    static void put(HttpExchange exchange) throws IOException {
        Page change = JSON.fromJson(new String(exchange.getRequestBody().readAllBytes()), Page.class);
        String want = exchange.getRequestHeaders().getFirst("If-Match");
        if (want == null) {
            //@ This API insists on a tag for every change.
            answer(exchange, 428, null, "");                            // say which version you have changed
            return;
        }
        //@ Comparing and writing must be one step, or two savers could both pass the check.
        synchronized (Main.class) {                                     // compare and write as one step
            if (!want.equals(tag())) {
                //@ Somebody was faster. Nothing is changed.
                answer(exchange, 412, tag(), "");
                return;
            }
            page = new Page(change.title() != null ? change.title() : page.title(), change.text() != null ? change.text() : page.text());
            answer(exchange, 200, tag(), "");
        }
    }

    static void api(HttpExchange exchange) throws IOException {
        try (exchange) {
            if (exchange.getRequestMethod().equals("PUT")) put(exchange);
            else get(exchange);
        }
    }

    static Answer call(String who, String method, Page body, String header, String value) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/pages/hours"))
                .method(method, body == null ? BodyPublishers.noBody() : BodyPublishers.ofString(JSON.toJson(body)));
        if (header != null) request.header(header, value);
        var answer = CLIENT.send(request.build(), BodyHandlers.ofString());
        String tag = answer.headers().firstValue("ETag").orElse(null);
        String note = header == null ? "" : header + " " + value;
        System.out.printf("%-6s %s %-28s -> %d, %d bytes, ETag %s%n", who, method, note, answer.statusCode(), answer.body().length(), tag);
        return new Answer(tag, answer.body());
    }

    static Answer look(String who) throws IOException, InterruptedException {
        return call(who, "GET", null, null, null);
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::api);
        server.start();
        String old = look("phone").tag();
        call("phone", "GET", null, "If-None-Match", old);
        System.out.println();
        String tagA = look("Asha").tag();
        String tagB = look("Ben").tag();
        call("Asha", "PUT", new Page(null, "Open from 8 to 5."), "If-Match", tagA);
        call("Ben", "PUT", new Page("Hours", null), "If-Match", tagB);
        Answer now = look("Ben");
        System.out.println("Ben now sees: " + JSON.fromJson(now.body(), Page.class).text());
        call("Ben", "PUT", new Page("Hours", null), "If-Match", now.tag());
        call("Carl", "PUT", new Page(null, "Closed."), null, null);
        System.out.println("at the end: " + JSON.toJson(page));
        server.stop(0);
    }
}
