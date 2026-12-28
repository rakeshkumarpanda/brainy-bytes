//@note SecureRandom makes the number, and the plain class Random would be wrong here. The server reads the text of the cookie by hand. In a project take Spring Session, which keeps sessions in Redis in this way.
// Sessions with a cookie: a random number in the browser, everything else on the server.
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.Base64;
import java.util.HexFormat;
import java.util.Optional;
import java.util.Set;
import redis.clients.jedis.RedisClient;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final RedisClient r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
    static final int IDLE = 1800;                               // half an hour without a request ends the session
    static final HttpClient http = HttpClient.newHttpClient();

    static String key(String sid) {                             // the store holds only a fingerprint of the number
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(sid.getBytes());
            //@ If the store is stolen, the thief gets fingerprints and no usable numbers. A fast hash is fine here, since the number is random and cannot be guessed.
            return "sess:" + HexFormat.of().formatHex(hash);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                 // every Java has SHA-256
        }
    }

    static String openSession(String user) {
        byte[] random = new byte[32];                           // 256 random bits
        //@ 32 random bytes. The class Random would be wrong here, because its numbers can be predicted.
        new SecureRandom().nextBytes(random);
        String sid = Base64.getUrlEncoder().withoutPadding().encodeToString(random);
        r.hset(key(sid), "user", user);
        r.expire(key(sid), IDLE);
        r.sadd("sessions:" + user, key(sid));
        return sid;
    }

    static void act(HttpExchange request) throws IOException {
        String jar = Optional.ofNullable(request.getRequestHeaders().getFirst("Cookie")).orElse("");
        String sid = Arrays.stream(jar.split("; ")).filter(cookie -> cookie.startsWith("__Host-sid="))
                .map(cookie -> cookie.substring("__Host-sid=".length())).findFirst().orElse("");
        String user = sid.isEmpty() ? null : r.hget(key(sid), "user");
        if (user != null) {
            //@ The idle clock starts again with each request.
            r.expire(key(sid), IDLE);                           // still in use, so the half hour starts again
        }
        String path = request.getRequestURI().getPath(), origin = request.getRequestHeaders().getFirst("Origin");
        //@ A second lock beside SameSite for everything that changes something.
        if (request.getRequestMethod().equals("POST") && !"https://shop.example".equals(origin)) {
            say(request, 403, "{\"error\": \"foreign page\"}", null);
        } else if (path.equals("/login")) {                     // the password was checked before, see the login program
            //@ The number the browser came with is ignored.
            String fresh = openSession("asha");                 // always a new number, never the one the browser came with
            say(request, 200, "{\"hello\": \"asha\"}", "__Host-sid=" + fresh + "; Path=/; Secure; HttpOnly; SameSite=Lax");
        } else if (user == null) {
            say(request, 401, "{\"error\": \"please log in\"}", null);
        } else if (path.equals("/logout-everywhere")) {
            r.del(r.smembers("sessions:" + user).toArray(String[]::new));
            r.del("sessions:" + user);
            say(request, 200, "{\"bye\": \"" + user + "\"}", "__Host-sid=; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=0");
        } else {
            say(request, 200, "{\"orders of\": \"" + user + "\"}", null);
        }
    }

    static void say(HttpExchange request, int status, String body, String cookie) throws IOException {
        try (request) {
            if (cookie != null) request.getResponseHeaders().set("Set-Cookie", cookie);
            request.getResponseHeaders().set("Cache-Control", "no-store");
            request.sendResponseHeaders(status, body.length());
            request.getResponseBody().write(body.getBytes());
        }
    }

    static class Browser {
        String sid, flags;

        Browser(String sid) { this.sid = sid; }

        String go(String method, String path, String origin) throws IOException, InterruptedException {
            var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + path)).method(method, BodyPublishers.noBody())
                    .header("Cookie", "__Host-sid=" + sid).header("Origin", origin).build();
            var answer = http.send(request, BodyHandlers.ofString());
            answer.headers().firstValue("Set-Cookie").ifPresent(cookie -> {
                String[] parts = cookie.substring(cookie.indexOf('=') + 1).split(";", 2);
                sid = parts[0];
                flags = parts[1];
            });
            return answer.statusCode() + " " + answer.body();
        }

        String go(String method, String path) throws IOException, InterruptedException {
            return go(method, path, "https://shop.example");
        }
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::act);
        server.start();

        String planted = "a-number-somebody-else-chose";
        Browser laptop = new Browser(planted), phone = new Browser("");
        System.out.println("before the login:  " + laptop.go("GET", "/orders"));
        System.out.println("login:             " + laptop.go("POST", "/login") + " | the old number was kept: " + laptop.sid.equals(planted));
        System.out.println("the cookie:        " + laptop.sid.length() + " characters |" + laptop.flags);
        System.out.println("orders:            " + laptop.go("GET", "/orders"));
        System.out.println("a foreign page:    " + laptop.go("POST", "/pay", "https://evil.example"));
        phone.go("POST", "/login");
        Set<String> stored = r.smembers("sessions:asha");
        System.out.println("sessions of asha:  " + stored.size() + " | the store knows the number itself: " + stored.stream().anyMatch(s -> s.contains(laptop.sid)));
        System.out.println("logout everywhere: " + phone.go("POST", "/logout-everywhere"));
        System.out.println("the laptop now:    " + laptop.go("GET", "/orders"));
        server.stop(0);
        r.close();
    }
}
