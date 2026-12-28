//@note The server is the small web server of the JDK, com.sun.net.httpserver. The HttpClient of Java does not follow a redirect and remembers nothing unless you ask for it, so the class Browser is the only memory.
// A real little server that answers with 301 or 302, and a browser that remembers what it is allowed to remember.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));

    record Link(String path, int status, String cache) {}

    //@ Three links with three kinds of answer.
    static final List<Link> LINKS = List.of(new Link("/a", 301, null), new Link("/b", 302, null), new Link("/c", 302, "private, max-age=90"));

    static volatile String target = "/old";
    static final AtomicInteger seen = new AtomicInteger();                  // the clicks that reached the server

    static HttpServer start() throws IOException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        for (Link link : LINKS) {
            server.createContext(link.path(), exchange -> {
                seen.incrementAndGet();
                //@ The browser goes where this header says.
                exchange.getResponseHeaders().set("Location", target);
                if (link.cache() != null) exchange.getResponseHeaders().set("Cache-Control", link.cache());
                exchange.sendResponseHeaders(link.status(), -1);            // -1 means without a body
                exchange.close();
            });
        }
        server.start();
        return server;
    }

    record Copy(String place, long until) {}
    record Click(String place, String how) {}

    static class Browser {
        static final HttpClient HTTP = HttpClient.newHttpClient();
        final Map<String, Copy> memory = new HashMap<>();

        Click click(String path, long second) throws IOException, InterruptedException {
            Copy known = memory.get(path);
            if (known != null && second < known.until()) return new Click(known.place(), "from memory");
            var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + path)).build();
            var answer = HTTP.send(request, BodyHandlers.discarding());
            String place = answer.headers().firstValue("Location").orElse("");
            String cache = answer.headers().firstValue("Cache-Control").orElse("");
            if (cache.contains("max-age=")) {
                memory.put(path, new Copy(place, second + Integer.parseInt(cache.split("max-age=")[1])));
            //@ No header is needed. This is the rule that surprises people.
            } else if (answer.statusCode() == 301) {                        // 301 may be kept without being asked to, 302 may not
                memory.put(path, new Copy(place, Long.MAX_VALUE));
            }
            return new Click(place, "asked, " + answer.statusCode());
        }
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        HttpServer server = start();
        for (Link link : LINKS) {
            var browser = new Browser();
            int wrong = 0;
            target = "/old";
            seen.set(0);
            System.out.println(link.path() + " (" + link.status() + ", " + link.cache() + ")");
            for (int n = 0; n < 6; n++) {                                   // one click each minute, the link is changed after the third
                //@ The owner changes the target in our table.
                if (n == 3) target = "/new";
                Click click = browser.click(link.path(), n * 60);
                boolean bad = !click.place().equals(target);
                if (bad) wrong++;
                System.out.printf("   %3d s  %-12s goes to %s%s%n", n * 60, click.how(), click.place(), bad ? "   WRONG PAGE" : "");
            }
            System.out.println("   the server counted " + seen + " of 6 clicks, " + wrong + " went to the wrong page");
        }
        server.stop(0);
    }
}
