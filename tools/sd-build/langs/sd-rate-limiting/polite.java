//@note The server is the small web server of the JDK with one virtual thread for each request, so a lock around the decision is needed here, too. The clients use java.net.http.HttpClient. It gives a refusal back as a normal answer and not as an exception.
// A server with a limit and two clients that each need 10 answers. One reads the waiting time, one does not.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.Executors;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8000"));
    //@ Four at once, then two per second for each key.
    static final double SIZE = 4, RATE = 2;
    static final HttpClient HTTP = HttpClient.newHttpClient();
    static final Map<String, Bucket> buckets = new HashMap<>();

    record Bucket(double tokens, double last) {}

    static double seconds() {
        return System.nanoTime() / 1e9;
    }

    static void shop(HttpExchange exchange) throws IOException {
        String who = exchange.getRequestHeaders().getFirst("X-Api-Key");
        double tokens;
        boolean ok;
        //@ One process, so a lock around the decision is enough here.
        synchronized (buckets) {
            double now = seconds();
            Bucket bucket = buckets.getOrDefault(who, new Bucket(SIZE, now));
            tokens = Math.min(SIZE, bucket.tokens() + (now - bucket.last()) * RATE);
            ok = tokens >= 1;
            buckets.put(who, new Bucket(ok ? tokens - 1 : tokens, now));
        }
        if (!ok) {
            double wait = (1 - tokens) / RATE;
            //@ Retry-After has whole seconds, so round up, or the client is early.
            exchange.getResponseHeaders().set("Retry-After", String.valueOf((int) wait + 1));
        }
        byte[] body = (ok ? "here you are" : "too many requests").getBytes();
        try (exchange) {
            //@ The status tells the program what happened.
            exchange.sendResponseHeaders(ok ? 200 : 429, body.length);
            exchange.getResponseBody().write(body);
        }
    }

    static HttpResponse<String> ask(String who) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/")).header("X-Api-Key", who).build();
        return HTTP.send(request, BodyHandlers.ofString());
    }

    static void client(String who, boolean patient) throws IOException, InterruptedException {
        int good = 0, refused = 0;
        double start = seconds();
        while (good < 10) {
            var answer = ask(who);
            if (answer.statusCode() == 200) {
                good++;
            } else {
                refused++;
                long wait = 1000 * answer.headers().firstValueAsLong("Retry-After").orElse(1);
                //@ The only difference between the two clients.
                Thread.sleep(patient ? wait : 10);
            }
        }
        String shown = patient ? String.valueOf(refused) : "more than " + refused / 100 * 100;
        System.out.printf("%-8s %d answers, refused %s times, finished after about %d s%n", who, good, shown, Math.round(seconds() - start));
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        System.setProperty("sun.net.httpserver.nodelay", "true");       // headers and body leave without a pause
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::shop);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
        client("patient", true);
        client("hasty", false);
        server.stop(0);
    }
}
