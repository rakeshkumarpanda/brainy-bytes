//@note The JDK brings a small web server, HttpServer, and a client, HttpClient. The client gives the status only as a number, so the word OK is missing in the output.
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
    //@ The port comes from the environment, so you can choose a free one.
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));

    public static void main(String[] args) throws IOException, InterruptedException {
        //@ Listen on 127.0.0.1, your own machine.
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        //@ This block runs for every request.
        server.createContext("/", exchange -> {
            //@ The server prints each request it sees, so you can watch the order of events.
            System.out.println("server saw: " + exchange.getRequestMethod() + " " + exchange.getRequestURI()
                    + " from " + exchange.getRemoteAddress().getAddress().getHostAddress());
            //@ The body is only bytes. The server decides what to send back.
            byte[] body = ("Hello from the server. You asked for " + exchange.getRequestURI() + "\n").getBytes();
            exchange.getResponseHeaders().set("Content-Type", "text/plain; charset=utf-8");
            //@ The status 200 means OK. The second value becomes the header Content-Length.
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        //@ A virtual thread for each request. The server waits for connections in the background.
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
        System.out.println("server is listening on 127.0.0.1 port " + PORT);

        try (var client = HttpClient.newHttpClient()) {
            //@ The client side: open a TCP connection to the same address and port, and ask for a path.
            var question = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/menu?table=7")).build();
            var answer = client.send(question, BodyHandlers.ofString());
            System.out.println("client got: " + answer.statusCode());
            System.out.println("content type: " + answer.headers().firstValue("Content-Type").orElse("none"));
            System.out.println("body: " + answer.body().strip());

            try {
                //@ A port with no program behind it refuses the connection straight away.
                client.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + (PORT + 1) + "/")).build(), BodyHandlers.ofString());
            } catch (ConnectException e) {
                System.out.println("port " + (PORT + 1) + " answered: connection refused, no program listens there");
            }
        }
        server.stop(0);
    }
}
