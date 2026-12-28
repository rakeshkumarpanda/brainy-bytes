//@note The client is java.net.http.HttpClient, which hands over the body while it is still arriving. So the socket is not visible here, but the program takes the lines of the events apart by itself. In the server every event needs a flush, or it would wait in a buffer.
// Server-sent events over one open HTTP answer. The line breaks once, and the client goes on where it stopped.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.stream.Stream;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final HttpClient CLIENT = HttpClient.newHttpClient();
    static final List<String> log = Stream.of("paid", "packed", "on the way", "at the door", "delivered").map(s -> "order 12 is " + s).toList();

    static void send(HttpExchange exchange, String text) throws IOException {
        exchange.getResponseBody().write(text.getBytes());
        exchange.getResponseBody().flush();
    }

    static void events(HttpExchange exchange) throws IOException {
        String last = exchange.getRequestHeaders().getFirst("Last-Event-ID");
        //@ The place from which this listener wants to go on.
        int start = last == null ? 0 : Integer.parseInt(last);                  // 0 for somebody new
        //@ The length 0 means here that the length is not known. The answer simply goes on.
        exchange.getResponseHeaders().set("Content-Type", "text/event-stream");
        exchange.getResponseHeaders().set("Cache-Control", "no-store");
        exchange.sendResponseHeaders(200, 0);
        try (exchange) {
            send(exchange, "retry: 2000\n\n");                                  // try again after 2 seconds
            for (int number = start + 1; number <= log.size(); number++) {
                Thread.sleep(50);                                               // in real life: wait until something happens
                send(exchange, "id: " + number + "\ndata: " + log.get(number - 1) + "\n\n");
            }
            //@ A comment line. It is a sign of life and not an event.
            send(exchange, ": nothing new, but the line is alive\n\n");
        } catch (IOException | InterruptedException e) {
            // the listener has gone, so nobody needs the rest
        }
    }

    static String listen(String last, int stopAfter) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/orders/12/events")).header("Accept", "text/event-stream");
        if (last != null) request.header("Last-Event-ID", last);
        var answer = CLIENT.send(request.build(), BodyHandlers.ofInputStream());
        try (var lines = new BufferedReader(new InputStreamReader(answer.body()))) {
            Map<String, String> event = new HashMap<>();
            int got = 0;
            for (String line = lines.readLine(); line != null; line = lines.readLine()) {
                if (line.startsWith(":")) {
                    System.out.println("   a comment: " + line.substring(1).strip());
                } else if (!line.isEmpty()) {
                    String[] field = line.split(": ", 2);
                    event.put(field[0], field[1]);
                //@ Here the lines collected so far become one event.
                } else if (event.containsKey("data")) {                         // an empty line ends the event
                    last = event.get("id");
                    System.out.println("   event " + last + ": " + event.get("data"));
                    event.clear();
                    if (++got == stopAfter) {
                        System.out.println("   the tunnel begins, the line is dead");
                        break;
                    }
                }
            }
        }
        return last;
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/orders/12/events", Main::events);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
        System.out.println("first connection");
        String last = listen(null, 2);
        System.out.println("second connection, with Last-Event-ID: " + last);
        last = listen(last, -1);
        System.out.println("last event seen: " + last);
        server.stop(0);
    }
}
