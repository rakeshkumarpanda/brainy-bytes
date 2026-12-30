//@note HttpServer is the small web server of the Java library, and HttpClient hands over the body while it is still arriving. The wait of 0.4 seconds is a Future with a time limit. When the gateway closes the stream of an answer, the client closes the line to the model.
//@varies The times differ a little, and the first requests are slower because a Java program has to warm up. The number of words that a model makes after the reader has left depends on how soon the closed line is noticed, so it can be one or two more or less than in the Python run.
// A gateway that passes on words while they are made. Three fake models on real sockets: one refuses, one hangs, one works.
import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpServer;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

public class Main {
    record Ask(String id, int words, int breaksAt, int leavesAfter, boolean cancel) {}
    record Event(String kind, String data) {}
    record Model(String name, int port) {}
    record Seen(int words, double first, double whole) {}

    static final Gson JSON = new Gson();
    static final HttpClient CLIENT = HttpClient.newHttpClient();
    static final ExecutorService THREADS = Executors.newVirtualThreadPerTaskExecutor();
    static final Map<String, Integer> made = new ConcurrentHashMap<>();        // how many words each request cost at the model
    static List<Model> models = new ArrayList<>();

    static Ask body(HttpExchange line) throws IOException {
        return JSON.fromJson(new InputStreamReader(line.getRequestBody()), Ask.class);
    }

    static void begin(HttpExchange line, int code) throws IOException {
        line.getResponseHeaders().set("Content-Type", "text/event-stream");
        line.sendResponseHeaders(code, code == 200 ? 0 : -1);                  // 0 means that the length is not known, -1 no body
    }

    static void send(HttpExchange line, String kind, Object data) throws IOException {
        line.getResponseBody().write("event: %s\ndata: %s\n\n".formatted(kind, JSON.toJson(data)).getBytes());
        line.getResponseBody().flush();
    }

    static HttpHandler model(String name) {                                    // writes a word every 20 ms
        return line -> {
            Ask ask = body(line);
            try (line) {
                if (name.equals("refuses")) {
                    begin(line, 503);
                    return;
                }
                if (name.equals("hangs")) {
                    Thread.sleep(1500);
                    return;
                }
                begin(line, 200);
                for (int n = 1; n <= ask.words(); n++) {
                    //@ One word every 20 milliseconds.
                    Thread.sleep(20);
                    if (n == ask.breaksAt()) return;                           // the machine is gone in the middle of a sentence
                    made.put(ask.id(), n);
                    send(line, "word", "w" + n);
                }
                send(line, "end", Map.of("words", ask.words()));
            //@ Writing fails when nobody listens any more.
            } catch (IOException | InterruptedException e) {
                // nobody listens any more
            }
        };
    }

    /** The events of one answer, one after the other. */
    record Stream(BufferedReader lines) implements AutoCloseable {
        Event next() throws IOException {                                      // null when the line has ended
            String kind = null;
            for (String text = lines.readLine(); text != null; text = lines.readLine()) {
                if (text.startsWith("event: ")) kind = text.substring(7);
                if (text.startsWith("data: ")) return new Event(kind, text.substring(6));
            }
            return null;
        }

        public void close() throws IOException {
            lines.close();
        }
    }

    static Stream post(int port, Ask ask) throws IOException, InterruptedException {
        var q = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + "/")).POST(BodyPublishers.ofString(JSON.toJson(ask))).build();
        var answer = CLIENT.send(q, BodyHandlers.ofInputStream());
        if (answer.statusCode() != 200) throw new IOException("status " + answer.statusCode());
        return new Stream(new BufferedReader(new InputStreamReader(answer.body())));
    }

    record Begun(Stream stream, Event first) {}

    static Begun firstWord(int port, Ask ask) throws IOException, InterruptedException {
        Stream stream = post(port, ask);
        Event first = stream.next();
        if (first == null) throw new IOException("the answer is empty");
        return new Begun(stream, first);
    }

    static void gateway(HttpExchange line) throws IOException {
        Ask ask = body(line);
        List<String> tried = new ArrayList<>();
        try (line) {
            for (Model m : models) {
                var start = THREADS.submit(() -> firstWord(m.port(), ask));
                try {
                    //@ Wait for the beginning at most 0.4 seconds.
                    Begun begun = start.get(400, TimeUnit.MILLISECONDS);       // then try the next one
                    //@ The first word is here. Until this line another model could be asked.
                    passOn(line, ask, m.name(), tried, begun);
                    return;
                } catch (ExecutionException | TimeoutException e) {
                    start.cancel(true);
                    tried.add(m.name());
                }
            }
            begin(line, 503);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    static void passOn(HttpExchange line, Ask ask, String name, List<String> tried, Begun begun) throws IOException {
        try (Stream stream = begun.stream()) {
            begin(line, 200);
            send(line, "model", Map.of("name", name, "tried", tried));
            boolean gone = false, complete = false;
            for (Event event = begun.first(); event != null; event = nextOrEnd(stream)) {
                complete = event.kind().equals("end");
                try {
                    //@ Every word is passed on at once.
                    if (!gone) send(line, event.kind(), JSON.fromJson(event.data(), JsonElement.class));
                } catch (IOException e) {                                      // the reader has left
                    //@ The reader has left, so the gateway hangs up on the model. The end of the try block closes the stream.
                    if (ask.cancel()) return;                                  // so the model must stop as well
                    gone = true;
                }
            }
            //@ The answer broke off. The status 200 was sent long ago, so an event must say it.
            if (!complete && !gone) send(line, "error", "the answer broke off, please ask again");
        }
    }

    static Event nextOrEnd(Stream stream) {
        try {
            return stream.next();
        } catch (IOException e) {                                              // the line was cut
            return null;
        }
    }

    static int serve(HttpHandler handler) throws IOException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/", handler);
        server.setExecutor(THREADS);
        server.start();
        return server.getAddress().getPort();
    }

    static Seen client(int door, Ask ask) throws IOException, InterruptedException {
        long start = System.nanoTime();
        int words = 0;
        double first = 0;
        try (Stream stream = post(door, ask)) {
            for (Event event = stream.next(); event != null; event = stream.next()) {
                switch (event.kind()) {
                    case "model" -> {
                        var by = JSON.fromJson(event.data(), JsonObject.class);
                        System.out.println("  answered by " + by.get("name").getAsString() + ", tried before: " + by.get("tried"));
                    }
                    case "word" -> {
                        if (words++ == 0) first = (System.nanoTime() - start) / 1e9;
                    }
                    default -> System.out.println("  " + event.kind() + ": " + event.data());
                }
                if (words > 0 && words == ask.leavesAfter()) {
                    System.out.println("  the reader closes the window after " + words + " words");
                    break;
                }
            }
        }
        return new Seen(words, first, (System.nanoTime() - start) / 1e9);
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        for (String name : List.of("refuses", "hangs", "works")) models.add(new Model(name, serve(model(name))));
        int door = serve(Main::gateway);

        System.out.println("a long answer");
        Seen seen = client(door, new Ask("long", 100, 0, 0, true));
        System.out.printf("  first word after %.1f s, all %d words after %.1f s%n", seen.first(), seen.words(), seen.whole());
        //@ From now on the healthy model is asked first.
        models = models.reversed();                                            // the gateway has learned who works
        System.out.println("the same, asked again");
        seen = client(door, new Ask("again", 100, 0, 0, true));
        System.out.printf("  first word after %.2f s, all %d words after %.1f s%n", seen.first(), seen.words(), seen.whole());
        for (boolean cancel : new boolean[] {false, true}) {
            System.out.println("a reader who leaves, " + (cancel ? "and the model is stopped" : "and nobody tells the model"));
            client(door, new Ask("left " + cancel, 100, 0, 5, cancel));
            Thread.sleep(2600);
            System.out.println("  words made by the model: " + made.get("left " + cancel));
        }
        System.out.println("a machine that dies after 7 words");
        seen = client(door, new Ask("broken", 100, 8, 0, true));
        System.out.println("  words that the reader got: " + seen.words());
        System.exit(0);                                                        // the servers would run on for ever
    }
}
