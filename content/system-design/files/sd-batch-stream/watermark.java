// 5.4 Batch and stream processing
// Program "watermark" in Java, from the Brainy Bytes System Design subject.
// Run it with java watermark.java (Java 21 or newer).

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

public class Main {
    record Event(String source, int minute, int rupees) {}
    record Result(List<String> out, int dropped) {}

    static final List<Event> EVENTS = List.of(
        new Event("A", 1, 5), new Event("B", 2, 1), new Event("A", 4, 2), new Event("A", 7, 3), new Event("B", 6, 4), new Event("A", 12, 1),
        new Event("B", 3, 8), new Event("B", 11, 2), new Event("A", 9, 6), new Event("B", 16, 1), new Event("A", 17, 1));
    static final int SIZE = 5;

    /** slack: how far a source may be out of order. allowed: how long a closed window can still be corrected. */
    static Result run(int slack, int allowed) {
        Map<String, Integer> seen = new HashMap<>(Map.of("A", 0, "B", 0));
        Map<Integer, Integer> open = new TreeMap<>();            // a TreeMap keeps the windows in order
        Set<Integer> closed = new HashSet<>();
        List<String> out = new ArrayList<>();
        int dropped = 0, mark = 0;
        for (Event e : EVENTS) {
            int start = e.minute() - e.minute() % SIZE;
            if (start + SIZE + allowed <= mark) {
                dropped += e.rupees();                           // nobody waits for this window any more
            } else {
                int sum = open.merge(start, e.rupees(), Integer::sum);
                if (closed.contains(start)) out.add(start + ": corrected to " + sum);
            }
            seen.merge(e.source(), e.minute(), Integer::max);
            mark = Math.max(mark, Collections.min(seen.values()) - slack);       // the slowest source decides
            for (var window : open.entrySet()) {
                int s = window.getKey();
                if (s + SIZE <= mark && closed.add(s)) out.add(s + ": " + window.getValue());
            }
        }
        return new Result(out, dropped);
    }

    public static void main(String[] args) {
        for (int[] rule : new int[][] {{0, 0}, {4, 0}, {0, 5}}) {
            Result r = run(rule[0], rule[1]);
            System.out.printf("slack %d, allowed lateness %d: %s | dropped %d%n", rule[0], rule[1], String.join(", ", r.out()), r.dropped());
        }
    }
}
