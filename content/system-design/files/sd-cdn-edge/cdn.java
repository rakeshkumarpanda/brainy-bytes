// 2.3 CDNs and the edge
// Program "cdn" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java cdn.java (Java 21 or newer).

// A small edge server with a cache, in front of an origin. It obeys the Cache-Control header of the origin.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.regex.Pattern;

public class Main {
    static final int EDGE = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601")), ORIGIN = EDGE + 100;
    static final Pattern MAX_AGE = Pattern.compile("max-age=(\\d+)");
    static final HttpClient HTTP = HttpClient.newHttpClient();

    record Menu(String text, int version) {}
    record Copy(String body, String tag, long maxAge, long time) {
        boolean fresh() {
            return System.currentTimeMillis() - time < maxAge;
        }
    }

    static volatile Menu menu = new Menu("soup 90, tea 20", 1);
    static final AtomicInteger asked = new AtomicInteger();              // requests that reached the origin
    static final Map<String, Copy> store = new ConcurrentHashMap<>();

    static void reply(HttpExchange exchange, int status, String body, Map<String, String> headers) throws IOException {
        try (exchange) {
            headers.forEach(exchange.getResponseHeaders()::set);
            exchange.sendResponseHeaders(status, body.isEmpty() ? -1 : body.length());      // -1 means without a body
            if (!body.isEmpty()) exchange.getResponseBody().write(body.getBytes());
        }
    }

    static void origin(HttpExchange exchange) throws IOException {
        asked.incrementAndGet();
        if (exchange.getRequestURI().getPath().equals("/account")) {
            reply(exchange, 200, "Asha, 3 orders", Map.of("Cache-Control", "private, no-store"));
            return;
        }
        String tag = "\"v" + menu.version() + "\"";
        var headers = Map.of("ETag", tag, "Cache-Control", "max-age=1, stale-if-error=60");
        if (tag.equals(exchange.getRequestHeaders().getFirst("If-None-Match"))) {
            reply(exchange, 304, "", headers);
            return;
        }
        reply(exchange, 200, menu.text(), headers);
    }

    static void edge(HttpExchange exchange) throws IOException {
        String path = exchange.getRequestURI().getPath();
        Copy copy = store.get(path);
        if (copy != null && copy.fresh()) {
            reply(exchange, 200, copy.body(), Map.of("X-Cache", "HIT"));
            return;
        }
        HttpResponse<String> answer;
        try {
            answer = copy == null ? send(ORIGIN, path) : send(ORIGIN, path, "If-None-Match", copy.tag());
        } catch (IOException e) {                                        // the origin is down
            if (copy != null) reply(exchange, 200, copy.body(), Map.of("X-Cache", "STALE"));
            else reply(exchange, 502, "no answer from the origin", Map.of("X-Cache", "ERROR"));
            return;
        }
        long now = System.currentTimeMillis();
        if (copy != null && answer.statusCode() == 304) {                // not modified: the copy is good again
            store.put(path, new Copy(copy.body(), copy.tag(), copy.maxAge(), now));
            reply(exchange, 200, copy.body(), Map.of("X-Cache", "REVALIDATED"));
            return;
        }
        String rules = answer.headers().firstValue("Cache-Control").orElse("");
        var age = MAX_AGE.matcher(rules);
        if (age.find() && !rules.contains("private") && !rules.contains("no-store")) {
            String tag = answer.headers().firstValue("ETag").orElse("");
            store.put(path, new Copy(answer.body(), tag, Long.parseLong(age.group(1)) * 1000, now));
        }
        reply(exchange, 200, answer.body(), Map.of("X-Cache", "MISS"));
    }

    static HttpResponse<String> send(int port, String path, String... headers) throws IOException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path));
        if (headers.length > 0) request.headers(headers);
        try {
            return HTTP.send(request.build(), BodyHandlers.ofString());
        } catch (InterruptedException e) {
            throw new IOException(e);
        }
    }

    static void get(String path) throws IOException {
        int before = asked.get();
        var answer = send(EDGE, path);
        System.out.printf("  GET %-9s %d %-12s origin asked: %s  %s%n", path, answer.statusCode(), answer.headers().firstValue("X-Cache").orElse(""),
                asked.get() > before ? "yes" : "no ", answer.body());
    }

    static HttpServer serve(int port, HttpHandler handler) throws IOException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.createContext("/", handler);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
        return server;
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        HttpServer origin = serve(ORIGIN, Main::origin), edge = serve(EDGE, Main::edge);
        System.out.println("the first two visitors");
        get("/menu");
        get("/menu");
        Thread.sleep(1100);
        System.out.println("after the copy is too old");
        get("/menu");
        get("/menu");
        menu = new Menu("soup 95, tea 20", 2);
        System.out.println("the menu has changed at the origin");
        get("/menu");
        Thread.sleep(1100);
        System.out.println("a second later");
        get("/menu");
        System.out.println("a private page, twice");
        get("/account");
        get("/account");
        origin.stop(0);
        Thread.sleep(1100);
        System.out.println("the origin is down");
        get("/menu");
        get("/account");
        edge.stop(0);
    }
}
