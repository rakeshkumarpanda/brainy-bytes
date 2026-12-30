//@note The three servers are the small web server of the JDK, and the door asks the other two with java.net.http.HttpClient. The word volatile makes a change by main visible to the threads of the servers.
// A door in front of an old and a new program. First the new one only gets copies, then real customers.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse.BodyHandlers;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.CopyOnWriteArrayList;

public class Main {
    interface Rule { double price(int user, double amount); }
    interface Program { Answer answer(String path) throws IOException, InterruptedException; }
    record Answer(String body, String by) {}
    record Difference(int user, String before, String after) {}

    static final int BASE = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final int OLD = BASE, NEW = BASE + 1, DOOR = BASE + 2;
    static final HttpClient CLIENT = HttpClient.newHttpClient();

    static volatile boolean repaired = false, shadow = false;
    static volatile int percent = 0;
    static final List<Difference> differ = new CopyOnWriteArrayList<>();

    static double oldPrice(int user, double amount) {
        //@ The secret of the old program. Every 50th customer is a student.
        return user % 50 == 0 ? amount * 0.9 : amount;             // every 50th is a student. It is written nowhere
    }

    static double newPrice(int user, double amount) {
        //@ The new program learns the rule only in phase 3.
        return repaired && user % 50 == 0 ? amount * 0.9 : amount;
    }

    static Program program(String name, Rule rule) {
        return path -> {
            String[] parts = path.split("/");
            double price = rule.price(Integer.parseInt(parts[2]), Double.parseDouble(parts[3]));
            return new Answer(String.format(Locale.US, "%.2f", price), name);
        };
    }

    static HttpServer listen(int port, Program program) throws IOException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 0);
        server.createContext("/price", exchange -> {
            try (exchange) {
                var answer = program.answer(exchange.getRequestURI().getPath());
                exchange.getResponseHeaders().set("X-Answered-By", answer.by());
                exchange.sendResponseHeaders(200, answer.body().length());
                exchange.getResponseBody().write(answer.body().getBytes());
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });
        server.start();
        return server;
    }

    static Answer fetch(int port, String path) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
            .timeout(Duration.ofSeconds(5)).build();
        var answer = CLIENT.send(request, BodyHandlers.ofString());
        return new Answer(answer.body(), answer.headers().firstValue("X-Answered-By").orElse(""));
    }

    static Answer door(String path) throws IOException, InterruptedException {
        int user = Integer.parseInt(path.split("/")[2]);
        //@ Decided by the number of the customer. Chance would show him two different prices in one hour.
        if (user % 100 < percent) return fetch(NEW, path);         // the same customer always meets the same program
        var answer = fetch(OLD, path);
        if (shadow) {
            //@ The new program answers as well, and nobody is told.
            var copy = fetch(NEW, path);                           // compared and thrown away
            if (!copy.body().equals(answer.body())) {
                //@ This list is worth more than any document about the old system.
                differ.add(new Difference(user, answer.body(), copy.body()));
            }
        }
        return answer;
    }

    static void customers(String what) throws IOException, InterruptedException {
        differ.clear();
        var by = new ArrayList<String>();
        for (int user = 1; user <= 200; user++) by.add(fetch(DOOR, "/price/" + user + "/200").by());
        long old = by.stream().filter("old"::equals).count(), fresh = by.stream().filter("new"::equals).count();
        System.out.printf("%-32s old: %3d  new: %3d  differences: %d%n", what, old, fresh, differ.size());
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        System.setProperty("sun.net.httpserver.nodelay", "true");  // send small answers at once
        var servers = List.of(
            listen(OLD, program("old", Main::oldPrice)),
            listen(NEW, program("new", Main::newPrice)),
            listen(DOOR, Main::door));

        customers("1. the door only passes on");
        shadow = true;
        customers("2. copies for the new program");
        System.out.println("   customer, old, new: " + differ.subList(0, 2));
        repaired = true;
        customers("3. copies after the repair");
        percent = 10;
        customers("4. a tenth of the customers");
        percent = 100;
        customers("5. everybody");
        servers.forEach(server -> server.stop(0));
    }
}
