// 1.3 Latency numbers, percentiles and estimation
// Program "percentiles" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java percentiles.java (Java 21 or newer).

// 1,000 real requests to a local server. Most answer at once, a few hit a slow path, as real services do.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.util.Arrays;
import java.util.Random;
import java.util.Set;
import java.util.concurrent.Executors;
import java.util.stream.Collectors;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final Set<Integer> SLOW_PATHS = new Random(7).ints(0, 1000).distinct().limit(15).boxed().collect(Collectors.toSet());

    static void answer(HttpExchange exchange) throws IOException {
        int n = Integer.parseInt(exchange.getRequestURI().getPath().substring(1));
        try {
            Thread.sleep(SLOW_PATHS.contains(n) ? 50 : 1);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        exchange.sendResponseHeaders(200, 2);
        exchange.getResponseBody().write("ok".getBytes());
        exchange.close();
    }

    static double ask(int n) throws IOException {
        long start = System.nanoTime();
        try (var answer = URI.create("http://127.0.0.1:" + PORT + "/" + n).toURL().openStream()) {
            answer.readAllBytes();
        }
        return (System.nanoTime() - start) / 1e6;
    }

    static double pct(double[] sorted, double p) {
        return sorted[Math.max(0, (int) Math.ceil(p * sorted.length / 100) - 1)];
    }

    public static void main(String[] args) throws IOException {
        System.setProperty("sun.net.httpserver.nodelay", "true");
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::answer);
        var threads = Executors.newCachedThreadPool();
        server.setExecutor(threads);
        server.start();

        for (int i = 0; i < 500; i++) ask(1000);        // Java is slow in its first moments, so these requests are not counted
        double[] times = new double[1000];
        for (int n = 0; n < times.length; n++) times[n] = ask(n);
        server.stop(0);
        threads.shutdown();

        Arrays.sort(times);
        System.out.printf("requests %d, mean %.1f ms%n", times.length, Arrays.stream(times).average().orElse(0));
        for (String p : new String[] {"50", "90", "99", "99.9"}) {
            System.out.printf("p%-5s %6.1f ms%n", p, pct(times, Double.parseDouble(p)));
        }
        System.out.printf("max    %6.1f ms%n", times[times.length - 1]);
        System.out.println("slow requests: " + Arrays.stream(times).filter(t -> t > 25).count());
    }
}
