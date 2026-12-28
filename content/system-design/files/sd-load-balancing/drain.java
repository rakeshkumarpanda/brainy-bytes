// 2.1 Load balancers, proxies and gateways
// Program "drain" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java drain.java (Java 21 or newer).

// A release: server B is replaced while eight users keep sending requests that take 50 ms each.
// First B is simply switched off. Then it is drained: no new requests, finish the old ones, stop.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    static final int BASE = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final int A = BASE + 100, B = BASE + 200;
    static volatile List<Integer> pool;                    // where the balancer sends new requests

    static void sleep(int ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            throw new IllegalStateException(e);
        }
    }

    static HttpServer start(int port) throws IOException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.createContext("/", exchange -> {
            try (exchange) {
                sleep(50);
                exchange.sendResponseHeaders(200, -1);         // 200 OK, and the -1 means without a body
            }
        });
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
        return server;
    }

    static boolean request(HttpClient client, int port) {
        try {
            var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + "/")).build();
            return client.send(request, BodyHandlers.ofString()).statusCode() == 200;
        } catch (IOException e) {
            sleep(50);
            return false;
        } catch (InterruptedException e) {
            throw new IllegalStateException(e);
        }
    }

    record Result(int ok, int failed) {}

    static Result release(boolean polite) throws IOException {
        HttpServer serverA = start(A), serverB = start(B);
        pool = List.of(A, B);
        var openOn = Map.of(A, new AtomicInteger(), B, new AtomicInteger());
        AtomicInteger ok = new AtomicInteger(), failed = new AtomicInteger();

        // the end of this block waits for all users
        try (var client = HttpClient.newHttpClient(); var users = Executors.newVirtualThreadPerTaskExecutor()) {
            request(client, A);                            // the first request loads the classes of the client, so it does not count
            long stop = System.currentTimeMillis() + 1500;
            for (int n = 0; n < 8; n++) {
                int first = n;
                users.execute(() -> {
                    for (int i = first; System.currentTimeMillis() < stop; i++) {
                        List<Integer> now = pool;
                        int port = now.get(i % now.size());
                        openOn.get(port).incrementAndGet();
                        (request(client, port) ? ok : failed).incrementAndGet();
                        openOn.get(port).decrementAndGet();
                    }
                });
            }
            sleep(400);
            if (polite) {
                pool = List.of(A);
                while (openOn.get(B).get() > 0) sleep(5);
            }
            serverB.stop(0);
            if (!polite) {
                sleep(300);                                // the health check needs a moment to notice
                pool = List.of(A);
            }
        }
        serverA.stop(0);
        return new Result(ok.get(), failed.get());
    }

    public static void main(String[] args) throws IOException {
        for (boolean polite : new boolean[] {false, true}) {
            Result r = release(polite);
            System.out.println((polite ? "drained first" : "switched off ") + " -> failed requests: " + (r.failed() == 0 ? "none" : r.failed())
                    + " of about " + Math.round((r.ok() + r.failed()) / 10.0) * 10);
        }
    }
}
