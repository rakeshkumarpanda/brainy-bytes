//@note The value 0 for most stands for a client without a budget. The class HttpClient repeats a failed request only when the connection breaks, and never because of a status code.
// A client with a retry budget against a real server that counts what it receives.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.IntPredicate;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final AtomicInteger received = new AtomicInteger();
    static volatile IntPredicate broken = n -> false;                 // decides whether request number n fails

    static class Client {
        private static final HttpClient HTTP = HttpClient.newHttpClient();
        private static final HttpRequest REQUEST = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/")).build();
        private static final double RATIO = 0.1;
        private final int tries;
        private final int most;
        private double tokens;

        Client(int tries, int most) {
            this.tries = tries;
            this.most = most;
            tokens = most;
        }

        private boolean once() throws IOException, InterruptedException {
            return HTTP.send(REQUEST, BodyHandlers.discarding()).statusCode() == 200;
        }

        boolean get() throws IOException, InterruptedException {
            for (int attempt = 0; attempt < tries; attempt++) {
                boolean ok = once();
                //@ The client without a budget goes on, whatever happens.
                if (most == 0) {
                    if (ok) return true;
                    continue;
                }
                if (ok) {
                    //@ A success earns a tenth of a token.
                    tokens = Math.min(most, tokens + RATIO);
                    return true;
                }
                //@ A failure costs a whole one.
                tokens = Math.max(0, tokens - 1);
                //@ Half empty: report the failure and do not repeat.
                if (tokens <= most / 2.0) return false;
            }
            return false;
        }
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        System.setProperty("sun.net.httpserver.nodelay", "true");
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", exchange -> {
            //@ The server counts every request, wanted or not.
            int number = received.incrementAndGet();
            exchange.sendResponseHeaders(broken.test(number) ? 503 : 200, -1);
            exchange.close();
        });
        server.start();

        Map<String, IntPredicate> days = new LinkedHashMap<>();
        //@ A normal day with small accidents, and a day on which nothing works.
        days.put("one failure in 20", n -> n % 20 == 0);
        days.put("everything fails", n -> true);
        for (var day : days.entrySet()) {
            broken = day.getValue();
            System.out.println(day.getKey());
            Map<String, Client> clients = new LinkedHashMap<>();
            clients.put("no retries at all", new Client(1, 0));
            clients.put("up to 4 tries", new Client(4, 0));
            clients.put("4 tries with a budget", new Client(4, 10));
            for (var client : clients.entrySet()) {
                received.set(0);
                int good = 0;
                for (int click = 0; click < 200; click++) {
                    if (client.getValue().get()) good++;
                }
                System.out.printf("  %-22s 200 clicks, %3d succeeded, the server received %d%n", client.getKey(), good, received.get());
            }
        }
        server.stop(0);
    }
}
