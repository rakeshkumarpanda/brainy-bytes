// 7.3 Changing code and settings safely
// Program "config" in Java, from the Brainy Bytes System Design subject.
// Run it with java config.java (Java 21 or newer).

// One settings file, four ways to receive it. The program has room for 200 rules, as in a real case of 2025.
import java.util.List;
import java.util.function.Predicate;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

public class Main {
    static final int ROOM = 200;

    /** The code that really uses the file. It gives up when the rules do not fit. */
    static List<String> parse(String text) {
        var rules = List.of(text.split(" "));
        if (text.isBlank()) throw new IllegalArgumentException("no rules at all");
        if (rules.size() > ROOM) throw new IllegalArgumentException(rules.size() + " rules, room for " + ROOM);
        return rules;
    }

    /** A second description of the same file, written by another team. */
    static boolean otherCheck(String text) {
        return text.split(" ").length <= 1000;
    }

    static class Server {
        final boolean keepLast;
        List<String> rules = List.of("r1");
        boolean alive = true;
        String alarm = "";

        Server(boolean keepLast) {
            this.keepLast = keepLast;
        }

        void receive(String text) {
            try {
                rules = parse(text);
            } catch (IllegalArgumentException e) {
                alarm = e.getMessage();
                alive = keepLast;                          // without a last good copy the program dies
            }
        }

        boolean rings() {
            return !alarm.isEmpty();
        }
    }

    static String publish(String text, List<Server> fleet, Predicate<String> gate, List<Integer> steps) {
        if (!gate.test(text)) return "refused at the gate";
        int done = 0;
        for (int size : steps) {
            for (var server : fleet.subList(done, size)) server.receive(text);
            done = size;
            if (fleet.subList(0, done).stream().anyMatch(Server::rings)) return "stopped after " + done;
        }
        return "sent to all";
    }

    static boolean realCheck(String text) {                // the gate runs the very code that will read the file
        try {
            return !parse(text).isEmpty();
        } catch (IllegalArgumentException e) {
            return false;
        }
    }

    record Way(String name, boolean keep, Predicate<String> gate, List<Integer> steps) {}

    public static void main(String[] args) {
        String good = IntStream.range(0, 120).mapToObj(i -> "r" + i).collect(Collectors.joining(" "));
        String twice = good + " " + good;                  // each rule twice, because a query changed
        Predicate<String> noGate = text -> true;
        var ways = List.of(new Way("no protection       ", false, noGate, List.of(100)),
                new Way("other team's check  ", false, Main::otherCheck, List.of(100)),
                new Way("keep the last good  ", true, noGate, List.of(100)),
                new Way("steps of 1, 10, 100 ", true, noGate, List.of(1, 10, 100)),
                new Way("check with real code", true, Main::realCheck, List.of(1, 10, 100)));
        for (var way : ways) {
            var fleet = IntStream.range(0, 100).mapToObj(i -> new Server(way.keep())).toList();
            publish(good, fleet, way.gate(), way.steps());
            String what = publish(twice, fleet, way.gate(), way.steps());
            long alive = fleet.stream().filter(s -> s.alive).count();
            long alarms = fleet.stream().filter(Server::rings).count();
            System.out.printf("%s: %-20s alive %3d, saw the bad file %3d%n", way.name(), what, alive, alarms);
        }
    }
}
