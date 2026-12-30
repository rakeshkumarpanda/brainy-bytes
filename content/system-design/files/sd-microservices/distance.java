// 6.8 Monolith to microservices and back
// Program "distance" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" distance.java (Java 21 or newer).

// The same question three times: to a function, to a program on the same computer, and to one that is sometimes away.
import com.google.gson.Gson;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.time.Duration;
import java.util.Map;

public class Main {
    record Answer(int price) {}

    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final Map<String, Integer> PRICES = Map.of("book", 20, "pen", 2);
    static final Gson JSON = new Gson();
    static final HttpClient CLIENT = HttpClient.newHttpClient();

    static int price(String item) {
        return PRICES.get(item);
    }

    static void priceService(HttpExchange exchange) throws IOException {
        try (exchange) {
            String item = exchange.getRequestURI().getPath().substring(1);
            byte[] body = JSON.toJson(new Answer(price(item))).getBytes();
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
        }
    }

    static int ask(String item) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/" + item))
            .timeout(Duration.ofSeconds(2)).build();
        return JSON.fromJson(CLIENT.send(request, BodyHandlers.ofString()).body(), Answer.class).price();
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        System.setProperty("sun.net.httpserver.nodelay", "true");
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::priceService);
        server.start();

        final int N = 2000;
        for (int i = 0; i < 100_000; i++) price("book");   // the warm-up
        int total = 0, totalFar = 0;
        long start = System.nanoTime();
        for (int i = 0; i < N; i++) total += price("book");
        double near = System.nanoTime() - start;

        ask("book");                                       // open the connection before the clock starts
        start = System.nanoTime();
        for (int i = 0; i < N; i++) totalFar += ask("book");
        double far = System.nanoTime() - start;

        System.out.println("same answer: " + (total == totalFar));
        System.out.printf("function call: %8.2f microseconds%n", near / N / 1e3);
        System.out.printf("HTTP call:     %8.0f microseconds, over a network add the travel time%n", far / N / 1e3);
        System.out.printf("factor: more than %,.0f%n", Math.pow(10, Math.floor(Math.log10(far / near))));

        server.stop(0);                                    // the price service is gone
        System.out.println("function: " + price("pen"));
        try {
            System.out.println("service: " + ask("pen"));
        } catch (IOException e) {
            System.out.println("service: " + e.getClass().getSimpleName());
        }
    }
}
