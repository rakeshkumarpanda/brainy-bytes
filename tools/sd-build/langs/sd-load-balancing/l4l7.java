//@note The JDK has a small web server in com.sun.net.httpserver and a client in java.net.http. Every request and every copy of bytes runs on its own virtual thread, which costs almost nothing.
// The same client behind two kinds of load balancer. It opens two connections and sends three requests on each.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    static final int FRONT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final int[] APPS = {FRONT + 100, FRONT + 200};

    static HttpServer serve(int port, HttpHandler handler) throws IOException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.createContext("/", handler);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
        return server;
    }

    static void answer(HttpExchange exchange, String text) throws IOException {
        try (exchange) {
            exchange.sendResponseHeaders(200, text.length());
            exchange.getResponseBody().write(text.getBytes());
        }
    }

    //@ Two app servers with the same code. Only the name is different.
    static HttpHandler app(String name) {
        return exchange -> {
            //@ The app reads the client address from a header, because the connection itself comes from the balancer.
            String client = exchange.getRequestHeaders().getFirst("X-Forwarded-For");
            answer(exchange, name + " sees client " + (client != null ? client : "unknown, only the balancer"));
        };
    }

    static void pump(Socket from, Socket to) {           // copy bytes one way until the sender stops
        try (to) {
            //@ The heart of layer 4: copy bytes, look at nothing.
            from.getInputStream().transferTo(to.getOutputStream());
        } catch (IOException e) {
            // the other side has already closed
        }
    }

    static void layer4(ServerSocket listener) {          // decides once per connection, never reads the content
        try {
            for (int i = 0; i < 2; i++) {
                Socket client = listener.accept();
                //@ One decision for each connection: the first goes to A, the second to B.
                Socket server = new Socket("127.0.0.1", APPS[i % 2]);
                Thread.startVirtualThread(() -> pump(client, server));
                Thread.startVirtualThread(() -> pump(server, client));
            }
        } catch (IOException e) {
            System.out.println("layer 4 stopped: " + e);
        }
    }

    //@ The layer 7 balancer is itself a web server for the client. It reads each request and decides again.
    static HttpHandler layer7(HttpClient toApps) {
        var turn = new AtomicInteger();
        return exchange -> {
            //@ The balancer changes server on every request.
            int port = APPS[turn.getAndIncrement() % 2];
            String client = exchange.getRemoteAddress().getAddress().getHostAddress();
            //@ It is also a client, and it tells the app who the real client was.
            var request = HttpRequest.newBuilder(url(port, exchange.getRequestURI().getPath())).header("X-Forwarded-For", client).build();
            answer(exchange, send(toApps, request));
        };
    }

    static URI url(int port, String path) {
        return URI.create("http://127.0.0.1:" + port + path);
    }

    static String send(HttpClient client, HttpRequest request) throws IOException {
        try {
            return client.send(request, BodyHandlers.ofString()).body();
        } catch (InterruptedException e) {
            throw new IOException(e);
        }
    }

    static HttpClient newClient() {
        return HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
    }

    //@ The same client code talks to both balancers. A new HttpClient opens one connection and keeps it.
    static void client(String title) throws IOException {
        System.out.println(title);
        for (int n = 1; n <= 2; n++) {
            try (HttpClient client = newClient()) {
                for (int r = 1; r <= 3; r++) {
                    String text = send(client, HttpRequest.newBuilder(url(FRONT, "/menu")).build());
                    System.out.println("  connection " + n + ", request " + r + ": " + text);
                }
            }
        }
    }

    public static void main(String[] args) throws IOException {
        HttpServer a = serve(APPS[0], app("A")), b = serve(APPS[1], app("B"));

        try (var listener = new ServerSocket(FRONT, 50, InetAddress.getLoopbackAddress())) {
            Thread.startVirtualThread(() -> layer4(listener));
            client("layer 4 balancer");
        }

        try (HttpClient toApps = newClient()) {
            HttpServer front = serve(FRONT, layer7(toApps));
            client("layer 7 balancer");
            front.stop(0);
        }
        a.stop(0);
        b.stop(0);
    }
}
