// 7.1 Observability: seeing inside a running system
// Program "wide" in Java, from the Brainy Bytes System Design subject.
// Run it with java wide.java (Java 21 or newer).

// The same eight requests, once as sentences and once as events with fields.
import java.util.List;
import java.util.function.Function;

public class Main {
    record Event(int order, int status, int ms, String version, String country, String trace) {}

    static final List<String> SENTENCES = List.of(
        "order 71 done", "order 72 done", "could not finish order 73", "order 74 done",
        "ERROR order 75", "order 76 done", "order 77 done", "payment refused for 78");

    static final List<Event> EVENTS = List.of(
        new Event(71, 200, 80, "v41", "DE", "a1"), new Event(72, 200, 95, "v41", "IN", "b7"),
        new Event(73, 500, 31, "v42", "IN", "c2"), new Event(74, 200, 88, "v41", "US", "d9"),
        new Event(75, 500, 29, "v42", "DE", "e4"), new Event(76, 200, 90, "v41", "IN", "f0"),
        new Event(77, 200, 85, "v42", "US", "a8"), new Event(78, 500, 33, "v42", "IN", "b3"));

    static void failuresBy(String name, Function<Event, String> field, List<Event> bad) {
        System.out.println("failures by " + name);
        for (String value : EVENTS.stream().map(field).distinct().sorted().toList()) {
            var group = EVENTS.stream().filter(e -> field.apply(e).equals(value)).toList();
            long failed = group.stream().filter(bad::contains).count();
            System.out.println("  " + value + ": " + failed + " of " + group.size());
        }
    }

    public static void main(String[] args) {
        long found = SENTENCES.stream().filter(s -> s.toLowerCase().contains("error")).count();
        System.out.println("sentences with the word error: " + found);
        var bad = EVENTS.stream().filter(e -> e.status() >= 500).toList();
        System.out.println("events with status 500       : " + bad.size());

        failuresBy("version", Event::version, bad);
        failuresBy("country", Event::country, bad);
        System.out.println("traces to open: " + bad.stream().map(Event::trace).toList());
    }
}
