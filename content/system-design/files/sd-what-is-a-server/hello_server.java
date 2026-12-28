// 1.1 What happens when you open a link
// Program "hello_server" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java hello_server.java (Java 21 or newer).

// A real web server in about 40 lines: it listens on a port, reads requests and answers them.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.ConnectException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.concurrent.Executors;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));

    public static void main(String[] args) throws IOException, InterruptedException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", exchange -> {
            System.out.println("server saw: " + exchange.getRequestMethod() + " " + exchange.getRequestURI()
                    + " from " + exchange.getRemoteAddress().getAddress().getHostAddress());
            byte[] body = ("Hello from the server. You asked for " + exchange.getRequestURI() + "\n").getBytes();
            exchange.getResponseHeaders().set("Content-Type", "text/plain; charset=utf-8");
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
        System.out.println("server is listening on 127.0.0.1 port " + PORT);

        try (var client = HttpClient.newHttpClient()) {
            var question = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/menu?table=7")).build();
            var answer = client.send(question, BodyHandlers.ofString());
            System.out.println("client got: " + answer.statusCode());
            System.out.println("content type: " + answer.headers().firstValue("Content-Type").orElse("none"));
            System.out.println("body: " + answer.body().strip());

            try {
                client.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + (PORT + 1) + "/")).build(), BodyHandlers.ofString());
            } catch (ConnectException e) {
                System.out.println("port " + (PORT + 1) + " answered: connection refused, no program listens there");
            }
        }
        server.stop(0);
    }
}
