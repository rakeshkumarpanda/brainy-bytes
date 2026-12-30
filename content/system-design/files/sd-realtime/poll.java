// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Program "poll" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" poll.java (Java 21 or newer).

// Three pieces of news in three seconds. A client that asks every half second against one whose question stays open.
import com.google.gson.Gson;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.ArrayList;
import java.util.List;
import java.util.Scanner;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.locks.Condition;
import java.util.concurrent.locks.ReentrantLock;

public class Main {
    record News(String text, long at) {}

    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final Gson JSON = new Gson();
    static final HttpClient CLIENT = HttpClient.newHttpClient();
    static final ReentrantLock lock = new ReentrantLock();
    static final Condition arrived = lock.newCondition();
    static final List<News> news = new ArrayList<>();
    static int requests = 0;

    static void api(HttpExchange exchange) throws IOException {                 // /news?after=2&wait=10
        var query = new Scanner(exchange.getRequestURI().getQuery()).useDelimiter("[^0-9]+");
        int after = query.nextInt();
        long left = TimeUnit.SECONDS.toNanos(query.nextInt());
        String body;
        lock.lock();
        try {
            requests++;
            while (news.size() <= after && left > 0) left = arrived.awaitNanos(left);
            body = JSON.toJson(news.subList(after, news.size()));
        } catch (InterruptedException e) {
            throw new IOException(e);
        } finally {
            lock.unlock();
        }
        try (exchange) {
            exchange.sendResponseHeaders(200, body.length());
            exchange.getResponseBody().write(body.getBytes());
        }
    }

    static void add(long pause, String text) throws InterruptedException {
        Thread.sleep(pause);
        lock.lock();
        try {
            news.add(new News(text, System.nanoTime()));
            arrived.signalAll();                                                // wake every open question
        } finally {
            lock.unlock();
        }
    }

    static void writer() {                                                      // something happens after 0.7, 1.3 and 2.8 seconds
        try {
            add(700, "goal");
            add(600, "goal");
            add(1500, "end");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    static News[] ask(int after, int wait) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + "/news?after=" + after + "&wait=" + wait)).build();
        return JSON.fromJson(CLIENT.send(request, BodyHandlers.ofString()).body(), News[].class);
    }

    static void reader(String name, long pause, int wait) throws IOException, InterruptedException {
        news.clear();
        requests = 0;
        int seen = 0;
        List<String> delays = new ArrayList<>();
        Thread.startVirtualThread(Main::writer);
        while (seen < 3) {
            News[] fresh = ask(seen, wait);
            for (News n : fresh) delays.add("%.1f".formatted((System.nanoTime() - n.at()) / 1e9));
            seen += fresh.length;
            Thread.sleep(pause);
        }
        System.out.printf("%-16s about %2d requests, the news arrived %s s late%n", name, requests, delays);
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        System.setProperty("sun.net.httpserver.nodelay", "true");               // headers and body leave without a pause
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/news", Main::api);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.start();
        ask(0, 0);                                                              // the first request is slow, because Java still loads its classes
        reader("ask every 0.5 s", 500, 0);
        reader("ask every 0.1 s", 100, 0);
        reader("long polling", 0, 10);
        server.stop(0);
    }
}
