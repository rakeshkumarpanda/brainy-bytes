// 2.1 Load balancers, proxies and gateways
// Assignment: Find the server on the ring. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-ringfn.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Point(int at, String server) {}

static String owner(List<Point> ring, int position) {
    if (ring.isEmpty()) return null;
    TreeMap<Integer, String> sorted = new TreeMap<>();              // a map that keeps its keys in order
    for (Point p : ring) sorted.put(p.at(), p.server());
    Integer next = sorted.ceilingKey(position);                     // the first point that is equal or larger
    return sorted.get(next != null ? next : sorted.firstKey());     // none: over the top of the ring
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
        check("owner(List.of(new Point(50, \"A\"), new Point(150, \"B\"), new Point(300, \"C\")), 60)", "B", () -> owner(List.of(new Point(50, "A"), new Point(150, "B"), new Point(300, "C")), 60));
        check("owner(List.of(new Point(300, \"C\"), new Point(50, \"A\"), new Point(150, \"B\")), 150)", "B", () -> owner(List.of(new Point(300, "C"), new Point(50, "A"), new Point(150, "B")), 150));
        check("owner(List.of(new Point(50, \"A\"), new Point(150, \"B\"), new Point(300, \"C\")), 310)", "A", () -> owner(List.of(new Point(50, "A"), new Point(150, "B"), new Point(300, "C")), 310));
        check("owner(List.of(), 5)", "null", () -> owner(List.of(), 5));
    }
}
