// 1.5 The design interview method
// Assignment: The state of a parcel. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-state.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Scan(String eventId, int scannedAt, String status) {}

record State(int scans, String status) {
    // The tests compare this text. You do not have to change it.
    public String toString() {
        return "(" + scans + ", " + status + ")";
    }
}

static State state(List<Scan> scans) {
    Set<String> events = new HashSet<>();
    Scan latest = null;
    for (Scan scan : scans) {
        events.add(scan.eventId());                      // a set keeps every id once
        if (latest == null || scan.scannedAt() > latest.scannedAt()) latest = scan;
    }
    return new State(events.size(), latest == null ? null : latest.status());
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
        check("state(List.of(new Scan(\"a\", 1, \"in\"), new Scan(\"b\", 5, \"done\"), new Scan(\"c\", 3, \"moving\")))", "(3, done)", () -> state(List.of(new Scan("a", 1, "in"), new Scan("b", 5, "done"), new Scan("c", 3, "moving"))));
        check("state(List.of(new Scan(\"a\", 1, \"in\"), new Scan(\"a\", 1, \"in\")))", "(1, in)", () -> state(List.of(new Scan("a", 1, "in"), new Scan("a", 1, "in"))));
        check("state(List.of())", "(0, null)", () -> state(List.of()));
        check("state(List.of(new Scan(\"z\", 9, \"done\"), new Scan(\"y\", 2, \"in\"), new Scan(\"z\", 9, \"done\")))", "(2, done)", () -> state(List.of(new Scan("z", 9, "done"), new Scan("y", 2, "in"), new Scan("z", 9, "done"))));
    }
}
