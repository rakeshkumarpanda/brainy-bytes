// 8.16 Mock interviews and the final exam
// Program "partner" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" partner.java (Java 21 or newer).

import com.google.gson.Gson;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpHeaders;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.time.Duration;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Order(int id, int version, int cents) {}

    record Page(List<Order> orders, Integer next, String error) {}

    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final List<Order> ORDERS = List.of(new Order(1, 1, 1200), new Order(2, 1, 800), new Order(3, 1, 2500), new Order(4, 1, 400),
            new Order(5, 1, 1900), new Order(2, 2, 950), new Order(6, 1, 3000), new Order(7, 1, 700));    // order 2 was corrected and comes again
    static final Map<Integer, Integer> TROUBLE = Map.of(2, 429, 4, 500);     // the 2nd and the 4th request go wrong
    static final Gson GSON = new Gson();
    static final HttpClient CLIENT = HttpClient.newHttpClient();
    static volatile int count = 0;

    static void partner(HttpExchange exchange) throws IOException {
        count++;
        int status = TROUBLE.getOrDefault(count, 200);
        int at = Integer.parseInt(exchange.getRequestURI().getQuery().replace("after=", ""));
        int end = Math.min(at + 3, ORDERS.size());
        var page = status == 200 ? new Page(ORDERS.subList(at, end), end < ORDERS.size() ? end : null, null) : new Page(null, null, "try later");
        if (status == 429) exchange.getResponseHeaders().add("Retry-After", "1");
        byte[] data = GSON.toJson(page).getBytes();
        exchange.sendResponseHeaders(status, data.length);
        exchange.getResponseBody().write(data);
        exchange.close();
    }

    record Answer(int status, HttpHeaders headers, Page body) {}

    static Answer get(int after) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/orders?after=" + after))
                .timeout(Duration.ofSeconds(5)).build();
        var r = CLIENT.send(request, BodyHandlers.ofString());
        return new Answer(r.statusCode(), r.headers(), GSON.fromJson(r.body(), Page.class));
    }

    static int sum(Collection<Order> orders) {
        return orders == null ? 0 : orders.stream().mapToInt(Order::cents).sum();
    }

    static int hasty() throws IOException, InterruptedException {            // reads the first page, adds up, hopes
        var body = get(0).body();
        int total = sum(body.orders());
        while (body.next() != null) {
            body = get(body.next()).body();
            total += sum(body.orders());
        }
        return total;
    }

    /** Asks for one page until there is a real answer. */
    static Page patient(int after) throws IOException, InterruptedException {
        for (int attempt = 0; attempt < 5; attempt++) {
            var answer = get(after);
            int status = answer.status();
            if (status == 200) return answer.body();
            if (status != 429 && status < 500) throw new IOException("our own mistake: " + status);
            double wait = answer.headers().firstValue("Retry-After").map(Double::parseDouble).orElse(0.1 * Math.pow(2, attempt));
            System.out.println("  " + status + ", waiting " + wait + " s");
            Thread.sleep((long) (wait * 1000));
        }
        throw new IOException("the partner is down, go on later from " + after);
    }

    static class Store {
        Integer after = 0;
        final Map<Integer, Order> orders = new HashMap<>();
    }

    static int careful(Store store) throws IOException, InterruptedException {
        while (store.after != null) {
            var page = patient(store.after);
            for (var o : page.orders()) {
                store.orders.merge(o.id(), o, (old, fresh) -> fresh.version() > old.version() ? fresh : old);
            }
            store.after = page.next();                                       // only now, after the page is stored
        }
        return sum(store.orders.values());
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/orders", Main::partner);
        server.start();
        int hasty = hasty();
        System.out.println("hasty:   " + hasty + " cents after " + count + " requests");
        count = 0;
        var store = new Store();
        int total = careful(store);
        System.out.println("careful: " + total + " cents after " + count + " requests, " + store.orders.size() + " orders");
        server.stop(0);
        CLIENT.close();
    }
}
