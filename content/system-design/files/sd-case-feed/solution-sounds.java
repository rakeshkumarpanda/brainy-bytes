// 8.2 News feed and notifications
// Assignment: Which events may ring. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-sounds.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Event(int second, String id, String kind) {}

static List<String> sounds(List<Event> events, Set<String> off, int limit) {
    Set<String> seen = new HashSet<>();
    Deque<Integer> counted = new ArrayDeque<>();        // the seconds of the sounds that count, the oldest one first
    List<String> out = new ArrayList<>();
    for (Event e : events) {
        if (off.contains(e.kind()) || !seen.add(e.id())) continue;      // add says false for an id that was there
        if (e.kind().equals("order")) {
            out.add(e.id());
            continue;
        }
        while (!counted.isEmpty() && counted.peekFirst() <= e.second() - 3600) counted.pollFirst();
        if (counted.size() < limit) {
            counted.addLast(e.second());
            out.add(e.id());
        }
    }
    return out;
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("sounds(List.of(new Event(0, \"a\", \"comment\"), new Event(5, \"a\", \"comment\"), new Event(9, \"b\", \"ad\")), Set.of(\"ad\"), 2)", "[a]", () -> sounds(List.of(new Event(0, "a", "comment"), new Event(5, "a", "comment"), new Event(9, "b", "ad")), Set.of("ad"), 2));
        check("sounds(List.of(new Event(0, \"a\", \"reply\"), new Event(10, \"b\", \"reply\"), new Event(20, \"c\", \"order\"), new Event(30, \"d\", \"reply\")), Set.of(), 2)", "[a, b, c]", () -> sounds(List.of(new Event(0, "a", "reply"), new Event(10, "b", "reply"), new Event(20, "c", "order"), new Event(30, "d", "reply")), Set.of(), 2));
        check("sounds(List.of(new Event(0, \"a\", \"reply\"), new Event(3600, \"b\", \"reply\")), Set.of(), 1)", "[a, b]", () -> sounds(List.of(new Event(0, "a", "reply"), new Event(3600, "b", "reply")), Set.of(), 1));
        check("sounds(List.of(new Event(0, \"a\", \"reply\"), new Event(3599, \"b\", \"reply\"), new Event(3601, \"c\", \"reply\")), Set.of(), 1)", "[a, c]", () -> sounds(List.of(new Event(0, "a", "reply"), new Event(3599, "b", "reply"), new Event(3601, "c", "reply")), Set.of(), 1));
    }
}
