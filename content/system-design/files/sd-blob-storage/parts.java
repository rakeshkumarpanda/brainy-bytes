// 2.4 Object and blob storage
// Program "parts" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" parts.java (Java 21 or newer).

// A small object store that accepts a file in parts. The connection breaks once, and only one part is sent again.
import com.google.gson.Gson;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse;
import java.net.http.HttpResponse.BodyHandlers;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicLong;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final int MB = 1024 * 1024;
    static final int PART = 5 * MB;
    static final Gson JSON = new Gson();
    static final HttpClient HTTP = HttpClient.newHttpClient();

    record Tag(int number, String md5) {}

    static final Map<String, byte[]> objects = new ConcurrentHashMap<>();                   // finished objects
    static final Map<String, Map<Integer, byte[]>> uploads = new ConcurrentHashMap<>();     // uploads that are still open
    static final AtomicLong received = new AtomicLong();
    static final Set<Integer> breakOnce = new HashSet<>(Set.of(3));                         // part 3 breaks the first time

    static String hash(String algorithm, byte[] data) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance(algorithm).digest(data));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                 // every JDK has MD5 and SHA-256
        }
    }

    static void reply(HttpExchange exchange, int status, byte[] data) throws IOException {
        exchange.sendResponseHeaders(status, data.length == 0 ? -1 : data.length);          // -1 means without a body
        exchange.getResponseBody().write(data);
    }

    static void store(HttpExchange exchange) throws IOException {
        try (exchange) {
            String path = exchange.getRequestURI().getPath(), query = exchange.getRequestURI().getQuery();
            switch (exchange.getRequestMethod()) {
                case "POST" -> post(exchange, path, query);
                case "PUT" -> put(exchange, query);
                default -> {
                    byte[] object = objects.get(path);
                    reply(exchange, object != null ? 200 : 404, object != null ? object : "no such object".getBytes());
                }
            }
        }
    }

    static String field(String query, String name) {
        for (String pair : query.split("&")) {
            if (pair.startsWith(name + "=")) return pair.substring(name.length() + 1);
        }
        return "";
    }

    static void post(HttpExchange exchange, String path, String query) throws IOException {
        if (query.equals("uploads")) {                          // step 1: open an upload
            uploads.put("u1", new ConcurrentHashMap<>());
            reply(exchange, 200, "u1".getBytes());
            return;
        }
        Tag[] listed = JSON.fromJson(new String(exchange.getRequestBody().readAllBytes()), Tag[].class);
        var parts = uploads.get(field(query, "uploadId"));      // step 3: put the parts together
        var whole = new ByteArrayOutputStream();
        for (Tag tag : listed) {
            byte[] part = parts.get(tag.number());
            if (part == null || !hash("MD5", part).equals(tag.md5())) {
                reply(exchange, 400, "a part is missing or different".getBytes());
                return;
            }
            whole.writeBytes(part);
        }
        objects.put(path, whole.toByteArray());
        uploads.remove(field(query, "uploadId"));
        reply(exchange, 200, hash("SHA-256", objects.get(path)).getBytes());
    }

    static void put(HttpExchange exchange, String query) throws IOException {       // step 2: one part, in any order
        int number = Integer.parseInt(field(query, "partNumber"));
        int size = Integer.parseInt(exchange.getRequestHeaders().getFirst("Content-Length"));
        if (breakOnce.remove(number)) {
            received.addAndGet(exchange.getRequestBody().readNBytes(size / 2).length);
            return;                                             // half of the part has arrived, then silence
        }
        byte[] data = exchange.getRequestBody().readAllBytes();
        received.addAndGet(data.length);
        String md5 = hash("MD5", data);
        if (!md5.equals(exchange.getRequestHeaders().getFirst("X-MD5"))) {
            reply(exchange, 400, "damaged on the way".getBytes());
            return;
        }
        uploads.get(field(query, "uploadId")).put(number, data);
        reply(exchange, 200, md5.getBytes());
    }

    static HttpResponse<String> call(String method, String path, byte[] body, String... headers) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + path)).method(method, BodyPublishers.ofByteArray(body));
        if (headers.length > 0) request.headers(headers);
        return HTTP.send(request.build(), BodyHandlers.ofString());
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::store);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();

        var content = new ByteArrayOutputStream();
        for (int i = 0; i < 22 * MB / 32; i++) content.writeBytes(HexFormat.of().parseHex(hash("SHA-256", String.valueOf(i).getBytes())));
        byte[] video = content.toByteArray();
        System.out.println("the video has " + video.length / MB + " MB");
        String upload = call("POST", "/video.mp4?uploads", new byte[0]).body();
        List<Tag> tags = new ArrayList<>();
        for (int n = 1; (n - 1) * PART < video.length; n++) {
            byte[] piece = Arrays.copyOfRange(video, (n - 1) * PART, Math.min(n * PART, video.length));
            for (int attempt = 1; attempt <= 3; attempt++) {
                try {
                    var answer = call("PUT", "/video.mp4?partNumber=" + n + "&uploadId=" + upload, piece, "X-MD5", hash("MD5", piece));
                    System.out.println("  part " + n + ", " + piece.length / MB + " MB, attempt " + attempt + ": " + answer.statusCode());
                    tags.add(new Tag(n, answer.body()));
                    break;
                } catch (IOException e) {
                    System.out.println("  part " + n + ", attempt " + attempt + ": the connection broke");
                }
            }
        }
        System.out.println("before the last step: " + call("GET", "/video.mp4", new byte[0]).statusCode());
        var done = call("POST", "/video.mp4?uploadId=" + upload, JSON.toJson(tags).getBytes());
        System.out.println("complete: " + done.statusCode() + "  after it: " + call("GET", "/video.mp4", new byte[0]).statusCode());
        System.out.println("same content: " + done.body().equals(hash("SHA-256", video)));
        System.out.printf("sent %.1f MB for a file of %d MB%n", (double) received.get() / MB, video.length / MB);
        server.stop(0);
    }
}
