//@note The servers are the small web server of the JDK, and the client is java.net.http.HttpClient. Everything that the network can do to it is an IOException. The virtual threads keep a slow answer from blocking the next one.
// A small saboteur between a shop and its stock service. It can delay, answer with an error, or cut in the middle.
import com.google.gson.Gson;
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
import java.time.Duration;
import java.util.List;
import java.util.concurrent.Executors;

public class Main {
    record Stock(int left) {}

    static final int BASE = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final int STOCK = BASE, BETWEEN = BASE + 1;
    static final HttpClient CLIENT = HttpClient.newHttpClient();
    static final Gson JSON = new Gson();
    static volatile String mood = "calm";                           // what the saboteur does right now

    static void stock(HttpExchange exchange) throws IOException {
        try (exchange) {
            byte[] body = "{\"left\": 3}".getBytes();
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
        }
    }

    static void saboteur(HttpExchange exchange) throws IOException {
        try (exchange) {
            //@ One second late. The page waits only 0.3 seconds.
            if (mood.equals("slow")) Thread.sleep(1000);
            if (mood.equals("error")) {
                exchange.sendResponseHeaders(500, -1);
                return;
            }
            byte[] body = get(STOCK, exchange.getRequestURI().getPath(), 5000).body().getBytes();
            exchange.sendResponseHeaders(200, body.length);
            //@ The answer promises eleven bytes, sends four, and hangs up.
            exchange.getResponseBody().write(body, 0, mood.equals("cut") ? 4 : body.length);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    static HttpResponse<String> get(int port, String path, int millis) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
            .timeout(Duration.ofMillis(millis)).build();
        return CLIENT.send(request, BodyHandlers.ofString());
    }

    static HttpResponse<String> ask() throws IOException, InterruptedException {
        return get(BETWEEN, "/stock/7", 300);
    }

    static String careless() {
        try {
            return "only " + JSON.fromJson(ask().body(), Stock.class).left() + " left";
        } catch (Exception e) {
            //@ One handler for everything, with a comment that has cost many companies money.
            return "sold out";                                      // it will hardly ever happen
        }
    }

    static String careful() throws InterruptedException {
        try {
            var answer = ask();
            if (answer.statusCode() != 200) return "available, ask us";
            return "only " + JSON.fromJson(answer.body(), Stock.class).left() + " left";
        } catch (IOException e) {
            //@ Only the failures of the network. A mistake in our own code would still be visible.
            return "available, ask us";
        }
    }

    static HttpServer serve(int port, HttpHandler handler) throws IOException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.createContext("/", handler);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
        return server;
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        System.setProperty("sun.net.httpserver.nodelay", "true");  // send small answers at once
        var servers = List.of(serve(STOCK, Main::stock), serve(BETWEEN, Main::saboteur));
        get(BETWEEN, "/stock/7", 5000);                             // the first call is slow, because Java loads its classes

        System.out.println("mood     careless page       careful page");
        for (String next : List.of("calm", "slow", "error", "cut", "calm")) {
            mood = next;
            System.out.printf("%-8s %-19s %s%n", mood, careless(), careful());
        }
        servers.forEach(server -> server.stop(0));
        System.exit(0);                                             // the slow answers may still be on their way
    }
}
