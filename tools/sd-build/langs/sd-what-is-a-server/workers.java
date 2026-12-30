//@note HttpServer gets its style from an executor. Without one it handles all requests on a single thread. With the second executor every request gets its own virtual thread, the light kind of thread that Java has since version 21.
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
            //@ Every request sleeps 0.2 s, like a wait for the database. The processor is idle during the sleep.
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
        //@ Five clients at the same moment, each in its own thread. The end of the block waits for all of them.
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
        //@ No executor: one thread does everything. The handler and the port stay the same in the next line.
        test("one request at a time", null);
        test("a thread per request", Executors.newVirtualThreadPerTaskExecutor());
    }
}
