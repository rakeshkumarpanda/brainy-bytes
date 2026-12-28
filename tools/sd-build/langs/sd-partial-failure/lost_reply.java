//@note The server is the small web server of the JDK, and the client is java.net.http.HttpClient. Closing an exchange before an answer was sent cuts the connection. The client then throws an IOException.
// The money moves, and the answer gets lost. What does the client know, and what may it do?
import com.google.gson.Gson;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.InputStreamReader;
import java.net.ConnectException;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.time.Duration;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    record Order(int amount) {}
    record Answer(int left) {}

    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final Gson JSON = new Gson();
    static final AtomicInteger asha = new AtomicInteger(1000);              // her balance
    static final Map<String, String> answers = new ConcurrentHashMap<>();   // request key -> the answer that was given for it
    //@ The numbers of the requests whose answer will get lost. We choose the accident ourselves, so that it happens every time.
    static final Set<Integer> loseReply = ConcurrentHashMap.newKeySet();
    static final AtomicInteger seen = new AtomicInteger();

    static void bank(HttpExchange exchange) throws IOException {
        try (exchange) {
            int number = seen.incrementAndGet();
            Order order = JSON.fromJson(new InputStreamReader(exchange.getRequestBody()), Order.class);
            String key = exchange.getRequestHeaders().getFirst("Request-Key");
            //@ Seen before. The old answer is given again, and the account is not touched.
            String text = key == null ? null : answers.get(key);
            if (text == null) {
                //@ The work itself.
                text = JSON.toJson(new Answer(asha.addAndGet(-order.amount())));
                if (key != null) answers.put(key, text);
            }
            if (loseReply.contains(number)) {
                //@ The work is done, and now the line breaks before any answer.
                return;
            }
            exchange.sendResponseHeaders(200, text.length());
            exchange.getResponseBody().write(text.getBytes());
        }
    }

    static String pay(int amount, String key) throws InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/pay"))
            .timeout(Duration.ofSeconds(2))
            .POST(BodyPublishers.ofString(JSON.toJson(new Order(amount))));
        if (key != null) request.header("Request-Key", key);
        try (HttpClient client = HttpClient.newHttpClient()) {
            return "answer " + client.send(request.build(), BodyHandlers.ofString()).body();
        } catch (IOException e) {
            //@ All that the client learns is that no answer came.
            return "no answer (" + e.getMessage() + ")";
        }
    }

    static void show(String what, String answer) {
        System.out.println(what + " " + answer + " | balance on the server " + asha);
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/pay", Main::bank);
        server.start();

        try (var line = new Socket("127.0.0.1", PORT + 1)) {
            System.out.println("somebody listens on port " + line.getPort());
        } catch (ConnectException e) {
            System.out.println("1. never reached:   refused, so nothing happened. Balance " + asha);
        }

        loseReply.add(1);
        show("2. pay 100:        ", pay(100, null));
        show("   tried again:    ", pay(100, null));

        asha.set(1000);
        loseReply.add(3);
        //@ First and second try carry the same key.
        show("3. pay 100 with key", pay(100, "order-7"));
        show("   tried again:    ", pay(100, "order-7"));
        show("   a new order:    ", pay(100, "order-8"));
        server.stop(0);
    }
}
