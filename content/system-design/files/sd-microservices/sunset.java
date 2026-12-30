// 6.8 Monolith to microservices and back
// Program "sunset" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java sunset.java (Java 21 or newer).

// An old path of an API says goodbye in its headers, and a client that listens tells its owner.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.time.Duration;
import java.time.Instant;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.Locale;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final Instant OLD_SINCE = Instant.parse("2027-01-01T00:00:00Z");
    static final Instant GONE_ON = Instant.parse("2027-07-01T00:00:00Z");
    static final Instant TODAY = Instant.parse("2027-06-01T00:00:00Z");      // we pretend, so that the output is always the same
    static final DateTimeFormatter HTTP_DATE =
        DateTimeFormatter.ofPattern("EEE, dd MMM yyyy HH:mm:ss 'GMT'", Locale.US).withZone(ZoneOffset.UTC);

    static void api(HttpExchange exchange) throws IOException {
        try (exchange) {
            if (exchange.getRequestURI().getPath().startsWith("/v1/")) {
                var headers = exchange.getResponseHeaders();
                headers.set("Deprecation", "@" + OLD_SINCE.getEpochSecond());
                headers.set("Sunset", HTTP_DATE.format(GONE_ON));
                headers.set("Link", "</docs/move-to-v2>; rel=\"deprecation\"");
            }
            exchange.sendResponseHeaders(200, -1);
        }
    }

    static void call(HttpClient client, String path) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + path))
            .timeout(Duration.ofSeconds(5)).build();
        var answer = client.send(request, BodyHandlers.discarding());
        System.out.println(path + " " + answer.statusCode());
        for (String name : List.of("Deprecation", "Sunset", "Link")) {
            answer.headers().firstValue(name)
                .ifPresent(value -> System.out.println("   " + name + ": " + value));
        }
        answer.headers().firstValue("Sunset").ifPresent(value -> {
            var left = Duration.between(TODAY, HTTP_DATE.parse(value, Instant::from));
            System.out.println("   note to the owner: this path is gone in " + left.toDays() + " days");
        });
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::api);
        server.start();
        try (var client = HttpClient.newHttpClient()) {
            call(client, "/v2/orders");
            call(client, "/v1/orders");
        } finally {
            server.stop(0);
        }
    }
}
