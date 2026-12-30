// 1.1 What happens when you open a link
// Program "workers" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java workers.java (Java 21 or newer).

// Five requests at once against a server that handles one at a time, then against one that
// starts a thread per request. Each request waits 0.2 s, as if it were waiting for a database.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));

    static void slow(HttpExchange exchange) throws IOException {
        try {
            Thread.sleep(200);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        exchange.sendResponseHeaders(204, -1);          // done, and there is no body
        exchange.close();
    }

    static void oneRequest() {
        try (var answer = URI.create("http://127.0.0.1:" + PORT + "/").toURL().openStream()) {
            answer.readAllBytes();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    static double fiveAtOnce() {
        long start = System.nanoTime();
        try (var clients = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 5; i++) clients.execute(Main::oneRequest);
        }
        return (System.nanoTime() - start) / 1e9;
    }

    static void test(String name, Executor executor) throws IOException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::slow);
        server.setExecutor(executor);
        server.start();
        oneRequest();                        // Java loads its network classes on the first request, so this one is not counted
        double took = fiveAtOnce();
        server.stop(0);
        System.out.printf("%-24s 5 requests took %.1f s%n", name, took);
    }

    public static void main(String[] args) throws IOException {
        test("one request at a time", null);
        test("a thread per request", Executors.newVirtualThreadPerTaskExecutor());
    }
}
