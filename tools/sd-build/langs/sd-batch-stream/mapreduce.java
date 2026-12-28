//@note A worker is this same program, started as a second process with ProcessBuilder. Its standard input and output are the line to the coordinator, one short text for each message. One thread for each worker listens and puts what it hears into a queue.
//@varies The random numbers of Java are others than those of Python, so the words are counted a little differently and the conclusion is the same.
// A small MapReduce with real processes and real files. Two workers die in the middle.
import com.google.gson.Gson;
import java.io.IOException;
import java.io.PrintStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Queue;
import java.util.Random;
import java.util.Scanner;
import java.util.TreeMap;
import java.util.concurrent.BlockingQueue;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.TimeUnit;
import java.util.zip.CRC32;

public class Main {
    static final int REDUCERS = 3;
    static final long LEASE = 1000;                                  // milliseconds until a silent worker counts as dead
    static final Gson JSON = new Gson();

    /** The counts of some words, in the order of the words. */
    static class Counts extends TreeMap<String, Integer> {
        void add(String word, int n) {
            merge(word, n, Integer::sum);
        }
    }

    record Message(PrintStream worker, String text) {}

    static int reducerOf(String word) {
        CRC32 sum = new CRC32();
        sum.update(word.getBytes());
        //@ Every worker computes the same reducer for the same word.
        return (int) (sum.getValue() % REDUCERS);
    }

    /** Read one piece of the text and sort its words into one file per reducer. */
    static void mapTask(Path home, int nr) throws IOException {
        List<Counts> buckets = List.of(new Counts(), new Counts(), new Counts());
        for (String word : Files.readString(home.resolve("in-" + nr)).split(" ")) {
            buckets.get(reducerOf(word)).add(word, 1);               // a combiner: add up at once
        }
        for (int r = 0; r < REDUCERS; r++) save(home, "mid-" + nr + "-" + r, buckets.get(r));
    }

    /** Fetch the own part of every map result, bring equal words together and add them up. */
    //@ It gets the same bucket from every map task.
    static void reduceTask(Path home, int r, int maps) throws IOException {
        Counts total = new Counts();
        for (int nr = 0; nr < maps; nr++) load(home, "mid-" + nr + "-" + r).forEach(total::add);
        save(home, "out-" + r, total);
    }

    static Counts load(Path home, String name) throws IOException {
        return JSON.fromJson(Files.readString(home.resolve(name)), Counts.class);
    }

    static void save(Path home, String name, Counts data) throws IOException {
        Path part = home.resolve(name + "." + ProcessHandle.current().pid());
        Files.writeString(part, JSON.toJson(data));
        //@ The temporary file becomes the real one in a single step.
        Files.move(part, home.resolve(name), StandardCopyOption.ATOMIC_MOVE);     // the finished file appears in one moment
    }

    static void worker(Path home, int diesAt) throws IOException {
        var orders = new Scanner(System.in);
        for (int done = 0; ; done++) {
            System.out.println("give me work");
            if (!orders.hasNext()) return;                           // the coordinator has closed the line
            String kind = orders.next();
            int nr = orders.nextInt(), maps = orders.nextInt();
            //@ The worker has taken a task and dies.
            if (done == diesAt) Runtime.getRuntime().halt(1);        // took a task and says nothing any more
            if (kind.equals("map")) mapTask(home, nr);
            else reduceTask(home, nr, maps);
            System.out.println(kind + " " + nr);
        }
    }

    static PrintStream start(Path home, int diesAt, BlockingQueue<Message> inbox) throws IOException {
        var myself = ProcessHandle.current().info();
        List<String> command = new ArrayList<>(List.of(myself.command().orElseThrow()));
        command.addAll(List.of(myself.arguments().orElseThrow()));
        command.addAll(List.of(home.toString(), String.valueOf(diesAt)));
        Process process = new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.INHERIT).start();
        var line = new PrintStream(process.getOutputStream(), true);
        //@ When a worker dies, its line simply ends here. Its task runs into the time limit, as with a machine that is only silent.
        Thread.ofVirtual().start(() -> process.inputReader().lines().forEach(text -> inbox.add(new Message(line, text))));
        return line;
    }

    static int coordinator(Path home, int maps, Map<Integer, Integer> deaths) throws IOException, InterruptedException {
        BlockingQueue<Message> inbox = new LinkedBlockingQueue<>();
        List<PrintStream> workers = new ArrayList<>();
        for (int name = 0; name < 4; name++) workers.add(start(home, deaths.getOrDefault(name, -1), inbox));
        int again = 0;
        Queue<PrintStream> waiting = new ArrayDeque<>();
        //@ The second phase begins only when the first is complete.
        for (String kind : List.of("map", "reduce")) {
            Map<Integer, Long> state = new TreeMap<>();              // 0 = free, a time = given out, not there = done
            for (int nr = 0; nr < (kind.equals("map") ? maps : REDUCERS); nr++) state.put(nr, 0L);
            while (!state.isEmpty()) {
                Message message = inbox.poll(50, TimeUnit.MILLISECONDS);
                if (message != null && message.text().equals("give me work")) waiting.add(message.worker());
                else if (message != null && message.text().startsWith(kind)) {
                    state.remove(Integer.valueOf(message.text().split(" ")[1]));   // a second answer for the same task does no harm
                }
                for (var task : state.entrySet()) {
                    long now = System.currentTimeMillis(), since = task.getValue();
                    //@ Free are new tasks and those that were given out too long ago.
                    if (waiting.isEmpty() || now - since <= LEASE) continue;
                    if (since > 0) again++;
                    task.setValue(now);
                    waiting.remove().println(kind + " " + task.getKey() + " " + maps);
                }
            }
        }
        for (PrintStream worker : workers) worker.close();
        return again;
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 2) {
            worker(Path.of(args[0]), Integer.parseInt(args[1]));
            return;
        }
        Path home = Files.createTempDirectory("mr-");
        List<String> hundred = new ArrayList<>();                    // each word as often as it stands in 100 words
        Map.of("tea", 40, "rice", 25, "salt", 12, "milk", 10, "dal", 7, "ghee", 4, "egg", 2)
            .forEach((word, share) -> hundred.addAll(Collections.nCopies(share, word)));
        Collections.sort(hundred);
        var random = new Random(7);
        Counts everything = new Counts();
        for (int nr = 0; nr < 8; nr++) {
            List<String> words = new ArrayList<>();
            for (int i = 0; i < 20_000; i++) words.add(hundred.get(random.nextInt(100)));
            for (String word : words) everything.add(word, 1);
            Files.writeString(home.resolve("in-" + nr), String.join(" ", words));
        }
        //@ Which worker dies after how many finished tasks.
        int again = coordinator(home, 8, Map.of(1, 1, 2, 2));        // worker 1 dies at its 2nd task, worker 2 at its 3rd
        Map<String, Integer> result = new HashMap<>();
        for (int r = 0; r < REDUCERS; r++) {
            Counts part = load(home, "out-" + r);
            System.out.println("out-" + r + ": " + part);
            result.putAll(part);
        }
        System.out.println("tasks given out a second time: " + again);
        int sum = result.values().stream().mapToInt(Integer::intValue).sum();
        System.out.println("words: " + sum + "  same as counting in one program: " + result.equals(everything));
        try (var files = Files.walk(home)) {
            for (Path file : files.sorted(Comparator.reverseOrder()).toList()) Files.delete(file);
        }
    }
}
