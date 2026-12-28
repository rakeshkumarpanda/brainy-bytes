// 1.4 Requirements, availability and scalability
// Program "stateless" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" stateless.java (Java 21 or newer).

// Two app servers, six users, one crash. First the sessions live in the memory of each server, then in Redis.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.SetParams;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final int[] PORTS = {PORT, PORT + 100};
    static final HttpClient HTTP = HttpClient.newHttpClient();
    static RedisClient store;

    record User(String name, int home, String session) {}

    static HttpServer appServer(int port, boolean shared) throws IOException {
        Map<String, String> memory = new ConcurrentHashMap<>();
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.createContext("/login/", exchange -> {
            String name = exchange.getRequestURI().getPath().substring("/login/".length());
            String session = UUID.randomUUID().toString();
            if (shared) store.set("session:" + session, name, SetParams.setParams().ex(1800));
            else memory.put(session, name);
            try (exchange) {
                exchange.sendResponseHeaders(200, session.length());
                exchange.getResponseBody().write(session.getBytes());
            }
        });
        server.createContext("/me/", exchange -> {
            String session = exchange.getRequestURI().getPath().substring("/me/".length());
            String name = shared ? store.get("session:" + session) : memory.get(session);
            byte[] text = (name != null ? name : "please log in").getBytes();
            try (exchange) {
                exchange.sendResponseHeaders(name != null ? 200 : 401, text.length);
                exchange.getResponseBody().write(text);
            }
        });
        server.setExecutor(Executors.newCachedThreadPool());
        server.start();
        return server;
    }

    static HttpResponse<String> ask(int port, String path) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path)).build();
        return HTTP.send(request, BodyHandlers.ofString());
    }

    static void round(boolean shared) throws IOException, InterruptedException {
        System.out.println("sessions in " + (shared ? "Redis, shared by all servers" : "the memory of each server"));
        Map<Integer, HttpServer> servers = new HashMap<>();
        for (int port : PORTS) servers.put(port, appServer(port, shared));
        List<User> users = new ArrayList<>();
        for (String name : List.of("asha", "bilal", "chen", "dina", "emil", "farah")) {
            int port = PORTS[users.size() % 2];
            users.add(new User(name, port, ask(port, "/login/" + name).body()));
        }
        servers.remove(PORTS[1]).stop(0);
        int out = 0;
        for (User user : users) {
            int port = servers.containsKey(user.home()) ? user.home() : PORTS[0];
            var answer = ask(port, "/me/" + user.session());
            if (answer.statusCode() != 200) out++;
            System.out.printf("  %-6s %s  -> %d %s%n", user.name(), port != user.home() ? "moved" : "stays", answer.statusCode(), answer.body());
        }
        System.out.println("  logged out by the crash: " + out + " of " + users.size());
        for (HttpServer server : servers.values()) server.stop(0);
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        store = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
        round(false);
        round(true);
        store.close();
        System.exit(0);                                         // the thread pools of the servers would wait for more work
    }
}
