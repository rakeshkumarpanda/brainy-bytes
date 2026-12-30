//@note The servers are the small web server of the JDK, and each service calls the next one with java.net.http.HttpClient. SecureRandom and HexFormat make the ids.
// Three small services on real sockets. Each one passes on the header traceparent and reports its own span.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HexFormat;
import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

public class Main {
    record Span(String trace, String id, String parent, String name, long start, double ms) {}
    record Service(String name, int offset, int workMs, List<Integer> calls) {}

    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    //@ The form of the header, written as a pattern. Anything else is ignored.
    static final Pattern FORM = Pattern.compile("00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})");
    static final HttpClient CLIENT = HttpClient.newHttpClient();
    static final SecureRandom RANDOM = new SecureRandom();
    static final List<Span> spans = new CopyOnWriteArrayList<>();       // stands for the store of the tracing system
    static final List<Service> PLAN = List.of(
        new Service("gateway", 0, 20, List.of(1)), new Service("orders", 1, 30, List.of(2, 3)),
        new Service("stock", 2, 40, List.of()), new Service("payment", 3, 160, List.of()));

    static String random(int bytes) {
        byte[] id = new byte[bytes];
        RANDOM.nextBytes(id);
        return HexFormat.of().formatHex(id);
    }

    static void work(Service service, HttpExchange exchange) throws IOException {
        try (exchange) {
            var found = FORM.matcher(Objects.requireNonNullElse(exchange.getRequestHeaders().getFirst("traceparent"), ""));
            //@ Keep the trace id of the caller, or invent one at the beginning of the journey.
            boolean known = found.matches();
            String trace = known ? found.group(1) : random(16), parent = known ? found.group(2) : null;
            String flags = known ? found.group(3) : "01";
            //@ A new span id for the work of this service.
            String me = random(8);
            long start = System.nanoTime();
            Thread.sleep(service.workMs());
            for (int other : service.calls()) {                         // one after the other
                //@ Pass it on, with the own span id as the parent of the next one.
                get(other, "00-" + trace + "-" + me + "-" + flags);
            }
            //@ The report. It is sent when the work is done, so the last service reports first.
            spans.add(new Span(trace, me, parent, service.name(), start, (System.nanoTime() - start) / 1e6));
            exchange.sendResponseHeaders(200, -1);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    static void get(int offset, String traceparent) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + (PORT + offset) + "/"));
        if (traceparent != null) request.header("traceparent", traceparent);
        CLIENT.send(request.build(), BodyHandlers.discarding());
    }

    static void ask(String traceparent) throws IOException, InterruptedException {
        spans.clear();
        get(0, traceparent);
    }

    static long tens(double ms) {
        return Math.round(ms / 10) * 10;
    }

    //@ The tree is built from the field parent alone.
    static void show(String parent, int depth, long zero) {
        spans.stream().filter(s -> Objects.equals(s.parent(), parent)).sorted(Comparator.comparingLong(Span::start)).forEach(s -> {
            System.out.printf("%-16s starts at %3d ms, takes about %3d ms%n",
                "  ".repeat(depth) + s.name(), tens((s.start() - zero) / 1e6), tens(s.ms()));
            show(s.id(), depth + 1, zero);
        });
    }

    static Set<String> traces() {
        return spans.stream().map(Span::trace).collect(Collectors.toSet());
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var servers = new ArrayList<HttpServer>();
        for (var service : PLAN) {
            var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT + service.offset()), 0);
            server.createContext("/", exchange -> work(service, exchange));
            server.start();
            servers.add(server);
        }
        ask(null);                                                      // once for nothing, so that all classes are loaded

        ask(null);
        System.out.println("spans reported: " + spans.stream().map(Span::name).toList());
        System.out.println("different trace ids: " + traces().size());
        show(null, 0, spans.stream().mapToLong(Span::start).min().orElseThrow());
        ask("00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01");
        System.out.println("a caller with a trace of its own: " + traces());
        ask("00-" + "Z".repeat(32) + "-00f067aa0ba902b7-01");
        System.out.println("a broken header: trace id starts anew: " + (traces().size() == 1 && !spans.get(0).trace().contains("Z")));
        servers.forEach(server -> server.stop(0));
    }
}
