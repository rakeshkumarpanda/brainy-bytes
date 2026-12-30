// 7.3 Changing code and settings safely
// Program "rolling" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java rolling.java (Java 21 or newer).

// Three real copies of a program behind a small balancer. We replace them one by one while customers keep coming.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    static final int BASE = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final HttpClient CLIENT = HttpClient.newHttpClient();

    static void pause(long millis) {
        try {
            Thread.sleep(millis);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    /** The app itself. This part runs in a process of its own. */
    static void app(int port, String version) throws IOException {
        pause(400);                                                    // start up: load code, fill caches
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.createContext("/", exchange -> {
            String path = exchange.getRequestURI().getPath();
            if (path.equals("/")) pause(30);
            boolean ok = !(path.equals("/ready") && version.equals("v3"));       // v3 never becomes ready
            byte[] body = version.getBytes();
            exchange.sendResponseHeaders(ok ? 200 : 503, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        Runtime.getRuntime().addShutdownHook(new Thread(() -> server.stop(1)));
        server.start();
    }

    static Process start(int port, String version) throws IOException {
        String java = ProcessHandle.current().info().command().orElse("java");
        return new ProcessBuilder(java, "-cp", System.getProperty("java.class.path"), "Main", "" + port, version)
                .inheritIO().start();
    }

    record Answer(int status, String who) {}

    static Answer ask(int port, String path) {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
                .timeout(Duration.ofSeconds(2)).build();
        try {
            var response = CLIENT.send(request, BodyHandlers.ofString());
            return new Answer(response.statusCode(), response.body());
        } catch (IOException | InterruptedException e) {
            return new Answer(0, "nobody");
        }
    }

    static boolean ready(int port) {
        long end = System.nanoTime() + Duration.ofSeconds(2).toNanos();
        while (System.nanoTime() < end) {
            if (ask(port, "/ready").status() == 200) return true;
            pause(50);
        }
        return false;
    }

    static void rollout(String title, String version, boolean careful) throws IOException, InterruptedException {
        Map<Integer, Process> copies = new HashMap<>();
        for (int i = 0; i < 3; i++) copies.put(BASE + i, start(BASE + i, "v1"));
        for (int port : copies.keySet()) {
            if (!ready(port)) throw new IllegalStateException("copy " + port + " did not start");
        }
        List<Integer> inUse = new CopyOnWriteArrayList<>(copies.keySet());          // the list of the balancer
        var seen = new ConcurrentLinkedQueue<Answer>();
        var turn = new AtomicInteger();
        var stop = new AtomicBoolean();
        String result = "finished";

        try (var people = Executors.newVirtualThreadPerTaskExecutor()) {            // waits for them at the end
            for (int i = 0; i < 6; i++) {
                people.submit(() -> {
                    while (!stop.get()) seen.add(ask(inUse.get(turn.getAndIncrement() % 3), "/"));
                });
            }
            Thread.sleep(300);
            for (int i = 0; i < 3; i++) {
                int oldPort = BASE + i, newPort = BASE + 4 + i;
                if (!careful) {
                    copies.get(oldPort).destroyForcibly().waitFor();                // pull the plug
                    copies.put(oldPort, start(oldPort, version));                   // the balancer knows nothing of all this
                    Thread.sleep(800);
                    continue;
                }
                copies.put(newPort, start(newPort, version));                       // one more copy, so that nobody is missing
                if (!ready(newPort)) {
                    result = "stopped, the new copy never became ready";
                    break;
                }
                inUse.add(newPort);
                inUse.remove(Integer.valueOf(oldPort));                             // no new customers for the old copy
                Thread.sleep(200);                                                  // drain: answers that have begun may finish
                copies.remove(oldPort).destroy();                                   // this sends SIGTERM
            }
            stop.set(true);
        }
        for (var copy : copies.values()) copy.destroyForcibly().waitFor();
        long lost = seen.stream().filter(a -> a.status() != 200).count();
        var versions = seen.stream().filter(a -> a.status() == 200).map(Answer::who).distinct().sorted().toList();
        System.out.println(title + ": " + result);
        System.out.println("   answers from " + versions + ", failed: "
                + (lost > 0 ? Math.round(100.0 * lost / seen.size()) + "%" : "none"));
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        if (args.length > 0) {
            app(Integer.parseInt(args[0]), args[1]);
            return;
        }
        rollout("pull the plug             ", "v2", false);
        rollout("ready first, then drain   ", "v2", true);
        rollout("a version that is not well", "v3", true);
        CLIENT.close();
    }
}
