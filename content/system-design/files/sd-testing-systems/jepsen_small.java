// 6.9 Testing distributed systems
// Program "jepsen_small" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java jepsen_small.java (Java 21 or newer).

// The method of Jepsen in small: a real process, a saboteur with kill -9, a history, and an examiner.
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Collectors;
import java.util.stream.Stream;

public class Main {
    static void store(Path path, String mode) throws IOException {
        var waiting = new ArrayList<String>();
        for (String line : (Iterable<String>) new BufferedReader(new InputStreamReader(System.in)).lines()::iterator) {
            boolean read = line.equals("read");
            if (!read) waiting.add(line.split(" ")[1]);
            if (read || mode.equals("late") || waiting.size() == 5) {           // late: write first, confirm afterwards
                Files.write(path, waiting, StandardOpenOption.CREATE, StandardOpenOption.APPEND);
                waiting.clear();
            }
            System.out.println(read ? String.join(",", Files.readAllLines(path)) : "ok");
        }
    }

    record Store(Process process, PrintWriter in, BufferedReader answers) {
        static Store start(Path path, String mode) throws IOException {
            var me = ProcessHandle.current().info();
            var command = new ArrayList<>(List.of(me.command().orElseThrow()));
            command.addAll(List.of(me.arguments().orElseThrow()));
            command.addAll(List.of(path.toString(), mode));
            var process = new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.DISCARD).start();
            return new Store(process, new PrintWriter(process.outputWriter(), true), process.inputReader());
        }

        String say(String text) throws IOException {
            in.println(text);
            return answers.readLine();
        }
    }

    record Operation(int n, String answer) {}
    record Verdict(int confirmed, int unknown, Set<Integer> lost, Set<Integer> invented) {}

    static Verdict test(String mode, int seed) throws IOException, InterruptedException {
        var rng = new Random(seed);
        Path path = Files.createTempDirectory("store").resolve("store.txt");
        var store = Store.start(path, mode);
        var history = new ArrayList<Operation>();
        for (int n = 1; n <= 100; n++) {
            if (rng.nextDouble() < 0.05) {                                      // the saboteur
                store.in().println("add " + n);
                store.process().destroyForcibly().waitFor();                    // no goodbye, the process is gone
                history.add(new Operation(n, "unknown"));                       // we do not know, and we say so
                store = Store.start(path, mode);
            } else {
                history.add(new Operation(n, store.say("add " + n)));
            }
        }
        var found = Stream.of(store.say("read").split(",")).map(Integer::valueOf).collect(Collectors.toSet());
        store.in().close();
        store.process().waitFor();
        return examine(history, found);
    }

    static Set<Integer> with(String answer, List<Operation> history) {
        return history.stream().filter(op -> op.answer().equals(answer)).map(Operation::n)
            .collect(Collectors.toCollection(TreeSet::new));
    }

    static Verdict examine(List<Operation> history, Set<Integer> found) {
        var ok = with("ok", history);
        var unknown = with("unknown", history);
        var lost = new TreeSet<>(ok);
        lost.removeAll(found);
        var invented = new TreeSet<>(found);
        invented.removeAll(ok);
        invented.removeAll(unknown);
        return new Verdict(ok.size(), unknown.size(), lost, invented);
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        if (args.length == 2) {
            store(Path.of(args[0]), args[1]);
            return;
        }
        for (String mode : List.of("early", "late")) {
            System.out.println(mode + " " + test(mode, 7));
        }
    }
}
