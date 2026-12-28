//@note Each machine is this same class, started again with its name as an argument, so the six are real processes with memory of their own. A machine answers each question in a virtual thread. The lock is held only while it looks at its own data, never while it waits for another machine.
// A small key value store: six real processes, three copies, two confirmations. We kill machines and look at what is lost.
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import com.sun.net.httpserver.HttpServer;
import java.io.FileOutputStream;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.UUID;
import java.util.concurrent.Executors;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import java.util.zip.CRC32;

public class Main {
    static final int N = 3, W = 2, R = 2;
    static final List<String> NAMES = List.of("A", "B", "C", "D", "E", "F");
    static final Gson JSON = new Gson();
    static final HttpClient HTTP = HttpClient.newHttpClient();

    record Version(Set<String> seen, List<String> value) {}                  // the names of all versions behind it, and the value

    record Note(String owner, String key, List<Version> versions) {}

    record Stored(boolean ok, List<String> stored) {}

    /** What one asks a machine. Fields that a question does not need are null or false. */
    record Question(String key, String owner, List<Version> versions, boolean hints, List<String> value, Set<String> context, boolean strict) {
        static Question about(String key) {
            return new Question(key, null, null, false, null, Set.of(), false);
        }

        static Question copy(String key, String owner, List<Version> versions) {
            return new Question(key, owner, versions, false, null, null, false);
        }
    }

    /** One message to one machine, null if nobody answers. */
    static <T> T call(int port, String path, Question question, Class<T> type) {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path)).timeout(Duration.ofSeconds(3))
                .POST(BodyPublishers.ofString(JSON.toJson(question))).build();
        try {
            return JSON.fromJson(HTTP.send(request, BodyHandlers.ofString()).body(), type);
        } catch (IOException e) {
            return null;
        } catch (InterruptedException e) {
            throw new IllegalStateException(e);
        }
    }

    /** Throws away every version that another one already knows. */
    static List<Version> merge(Collection<Version> versions) {
        //@ A version is old if another one has seen everything that it has seen, and more.
        return versions.stream().distinct()
                .filter(v -> versions.stream().noneMatch(o -> o.seen().size() > v.seen().size() && o.seen().containsAll(v.seen())))
                .sorted(Comparator.comparing(v -> v.value().toString())).toList();
    }

    static class Machine {
        final String me;
        final Map<String, Integer> ports;
        final Map<String, List<Version>> data = new LinkedHashMap<>();
        final Map<String, List<Note>> hints = new LinkedHashMap<>();
        final FileOutputStream diary;

        Machine(String me, Map<String, Integer> ports, Path folder) throws IOException {
            this.me = me;
            this.ports = ports;
            Path path = folder.resolve(me + ".log");
            //@ After a kill the diary on the disk is read again.
            if (Files.exists(path)) Files.readAllLines(path).forEach(line -> take(JSON.fromJson(line, Note.class)));
            diary = new FileOutputStream(path.toFile(), true);
        }

        private void take(Note note) {
            if (note.owner().equals(me)) {
                data.merge(note.key(), note.versions(), (a, b) -> merge(Stream.concat(a.stream(), b.stream()).toList()));
            } else {
                //@ The note: for whom, which key, which versions.
                hints.computeIfAbsent(note.owner(), owner -> new ArrayList<>()).add(note);       // kept apart for its real owner
            }
        }

        synchronized void keep(Note note) throws IOException {
            take(note);
            diary.write((JSON.toJson(note) + "\n").getBytes());
            //@ The value is forced to the disk before the machine says yes.
            diary.getFD().sync();                                            // only now may we say yes
        }

        synchronized List<Version> look(String key, boolean withHints) {
            List<Version> found = new ArrayList<>(data.getOrDefault(key, List.of()));
            if (!withHints) return found;
            hints.values().stream().flatMap(List::stream).filter(note -> note.key().equals(key)).forEach(note -> found.addAll(note.versions()));
            return merge(found);
        }

        synchronized Map<String, List<Note>> openNotes() {
            Map<String, List<Note>> copy = new LinkedHashMap<>();
            hints.forEach((owner, notes) -> copy.put(owner, List.copyOf(notes)));
            return copy;
        }

        synchronized void forget(String owner, List<Note> notes) {
            hints.get(owner).removeAll(notes);
        }

        List<String> deliver() {                                             // give the kept copies to owners that are back
            List<String> done = new ArrayList<>();
            openNotes().forEach((owner, notes) -> {
                for (Note note : notes) {
                    if (call(ports.get(owner), "/copy", Question.copy(note.key(), null, note.versions()), Stored.class) == null) return;
                }
                //@ A note is thrown away only after the owner has confirmed it.
                forget(owner, notes);
                done.add(me + " gives " + notes.size() + " to " + owner);
            });
            return done;
        }

        List<Version> get(List<String> walk, String key) {
            var question = new Question(key, null, null, true, null, null, false);
            List<Version> found = new ArrayList<>();
            int replies = 0;
            for (String name : walk) {
                Version[] versions = call(ports.get(name), "/look", question, Version[].class);
                if (versions == null) continue;
                found.addAll(List.of(versions));
                //@ The first two machines on the walk that answer.
                if (++replies == R) break;
            }
            return merge(found);
        }

        Stored put(List<String> homes, List<String> others, Question q) {
            Set<String> seen = new TreeSet<>(q.context());
            //@ The new version lists what the customer had seen, and adds its own name.
            seen.add(me + UUID.randomUUID());
            var versions = List.of(new Version(seen, q.value()));
            List<String> stored = new ArrayList<>();
            for (String home : homes) {
                if (call(ports.get(home), "/copy", Question.copy(q.key(), null, versions), Stored.class) != null) {
                    stored.add(home);
                    continue;
                }
                //@ Strict: a silent home is not replaced.
                while (!q.strict() && !others.isEmpty()) {                   // the owner is silent: the next machine keeps it with a note
                    String other = others.removeFirst();
                    if (call(ports.get(other), "/copy", Question.copy(q.key(), home, versions), Stored.class) == null) continue;
                    stored.add(other + " for " + home);
                    break;
                }
            }
            return new Stored(stored.size() >= W, stored);
        }

        Object answer(String path, Question q) throws IOException {
            var crc = new CRC32();
            crc.update(q.key().getBytes());
            int start = (int) (crc.getValue() % NAMES.size());               // here every machine has one piece of the ring
            List<String> walk = Stream.concat(NAMES.stream().skip(start), NAMES.stream().limit(start)).toList();
            List<String> homes = walk.subList(0, N);
            return switch (path) {
                case "/copy" -> {
                    keep(new Note(q.owner() == null ? me : q.owner(), q.key(), q.versions()));
                    yield new Stored(true, List.of());
                }
                case "/look" -> look(q.key(), q.hints());
                case "/deliver" -> deliver();
                case "/homes" -> homes;
                case "/get" -> get(walk, q.key());
                default -> put(homes, new ArrayList<>(walk.subList(N, walk.size())), q);
            };
        }

        void serve() throws IOException {
            var server = HttpServer.create(new InetSocketAddress("127.0.0.1", ports.get(me)), 0);
            server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
            server.createContext("/", exchange -> {
                var question = JSON.fromJson(new String(exchange.getRequestBody().readAllBytes()), Question.class);
                byte[] text = JSON.toJson(answer(exchange.getRequestURI().getPath(), question)).getBytes();
                exchange.sendResponseHeaders(200, text.length);
                exchange.getResponseBody().write(text);
                exchange.close();
            });
            server.start();
        }
    }

    /** The part of the program that starts the machines, kills some and talks to them. */
    static class Shop {
        static final String KEY = "cart:mia";
        final Map<String, Integer> ports = new LinkedHashMap<>();
        final Map<String, Process> machines = new LinkedHashMap<>();
        final Path folder = Files.createTempDirectory("store");

        Shop() throws IOException {
            for (String name : NAMES) {
                try (var socket = new ServerSocket(0)) {                     // a free port
                    ports.put(name, socket.getLocalPort());
                }
            }
        }

        void start(String name) throws IOException, InterruptedException {
            String java = ProcessHandle.current().info().command().orElse("java");
            machines.put(name, new ProcessBuilder(java, "-cp", System.getProperty("java.class.path"), "Main", name, JSON.toJson(ports), folder.toString())
                    .inheritIO().start());
            while (look(name) == null) Thread.sleep(50);
        }

        void kill(String name) throws InterruptedException {
            //@ A hard kill. The process cannot save anything any more.
            machines.get(name).destroyForcibly().waitFor();
        }

        Version[] look(String name) {
            return call(ports.get(name), "/look", Question.about(KEY), Version[].class);
        }

        static List<List<String>> values(Version[] versions) {
            return Stream.of(versions).map(Version::value).toList();
        }

        String held(List<String> homes) {
            return homes.stream().map(name -> name + ": " + values(look(name))).collect(Collectors.joining(", ", "{", "}"));
        }

        void run() throws IOException, InterruptedException {
            for (String name : NAMES) start(name);
            List<String> homes = List.of(call(ports.get("A"), "/homes", Question.about(KEY), String[].class));
            String front = NAMES.stream().filter(name -> !homes.contains(name)).findFirst().orElseThrow();      // we always talk to a machine that will not be killed
            int port = ports.get(front);
            System.out.println("homes of " + KEY + " are " + homes + " and we talk to " + front);
            System.out.println("put tea:              " + put(port, List.of("tea"), Set.of(), false));
            Set<String> context = call(port, "/get", Question.about(KEY), Version[].class)[0].seen();

            kill(homes.get(0));
            kill(homes.get(1));
            System.out.println("\n" + homes.get(0) + " and " + homes.get(1) + " are killed");
            System.out.println("strict put:           " + put(port, List.of("tea", "salt"), context, true));
            System.out.println("put tea and milk:     " + put(port, List.of("tea", "milk"), context, false));
            Version[] both = call(port, "/get", Question.about(KEY), Version[].class);
            System.out.println("get:                  " + values(both));
            Set<String> union = new TreeSet<>(), seen = new TreeSet<>();
            for (Version version : both) {
                union.addAll(version.value());
                seen.addAll(version.seen());
            }
            //@ The union, with the packet of everything the shop had seen.
            System.out.println("put the union:        " + put(port, List.copyOf(union), seen, false));
            System.out.println("get:                  " + values(call(port, "/get", Question.about(KEY), Version[].class)));

            start(homes.get(0));
            start(homes.get(1));
            System.out.println("\n" + homes.get(0) + " and " + homes.get(1) + " are back");
            System.out.println("what the homes hold:  " + held(homes));
            List<String> deliveries = new ArrayList<>();
            for (String name : NAMES) deliveries.addAll(List.of(call(ports.get(name), "/deliver", Question.about(KEY), String[].class)));
            System.out.println("delivery:             " + deliveries);
            System.out.println("what the homes hold:  " + held(homes));
        }

        static String put(int port, List<String> value, Set<String> context, boolean strict) {
            return JSON.toJson(call(port, "/put", new Question(KEY, null, null, false, value, context, strict), Stored.class));
        }
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        if (args.length > 0) {                                               // this process is one of the six machines
            Map<String, Integer> ports = JSON.fromJson(args[1], new TypeToken<Map<String, Integer>>() {});
            new Machine(args[0], ports, Path.of(args[2])).serve();
            return;
        }
        var shop = new Shop();
        try {
            shop.run();
        } finally {
            shop.machines.values().forEach(Process::destroyForcibly);
        }
    }
}
