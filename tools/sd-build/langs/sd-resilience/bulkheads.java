//@note The pools are thread pools with a fixed number of threads. In a real project the class Bulkhead of Resilience4j limits the number of calls to one neighbour.
// One service, two neighbours on a real server. The reviews hang, the stock is healthy.
import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.function.Function;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final HttpClient HTTP = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();

    static HttpServer neighbours() throws Exception {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 100);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.createContext("/", exchange -> {
            try {
                //@ The reviews hang. The stock is as quick as ever.
                Thread.sleep(exchange.getRequestURI().getPath().equals("/reviews") ? 2000 : 20);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            exchange.sendResponseHeaders(200, 2);
            exchange.getResponseBody().write("ok".getBytes());
            exchange.close();
        });
        server.start();
        return server;
    }

    static void fetch(String path) throws Exception {
        HTTP.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + path)).build(), BodyHandlers.ofString());
    }

    /** 20 customers want reviews and 20 want to buy. Who has waited less than half a second? */
    static int minute(Function<String, ExecutorService> poolFor) throws Exception {
        List<Future<Boolean>> jobs = new ArrayList<>();
        for (int i = 0; i < 20; i++) {
            for (String path : List.of("/reviews", "/stock")) {
                //@ The clock starts when the customer comes and not when a worker has time for him.
                long came = System.nanoTime();
                jobs.add(poolFor.apply(path).submit(() -> {
                    fetch(path);
                    return path.equals("/stock") && System.nanoTime() - came < 500_000_000L;
                }));
            }
        }
        int quick = 0;
        for (Future<Boolean> job : jobs) if (job.get()) quick++;
        return quick;
    }

    public static void main(String[] args) throws Exception {
        HttpServer server = neighbours();
        fetch("/stock");                                          // the first request is slow in Java, so it does not count
        //@ Everybody shares the same ten workers.
        try (var one = Executors.newFixedThreadPool(10)) {
            System.out.println("one pool of 10 workers:     buyers served quickly: " + minute(path -> one) + " of 20");
        }
        //@ The same ten workers, divided.
        try (var reviews = Executors.newFixedThreadPool(4); var stock = Executors.newFixedThreadPool(6)) {
            Map<String, ExecutorService> shares = Map.of("/reviews", reviews, "/stock", stock);
            System.out.println("4 for reviews, 6 for stock: buyers served quickly: " + minute(shares::get) + " of 20");
        }
        server.stop(0);
        HTTP.close();
    }
}
