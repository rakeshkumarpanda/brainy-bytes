// 8.15 Staff level design
// Assignment: The longest chain. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-chain.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Piece(int weeks, List<String> needs) {}

/** end is null if pieces wait for each other in a circle. */
record Programme(Integer end, List<String> critical) {
    public String toString() {
        return "(" + end + ", " + critical + ")";
    }
}

static Programme programme(Map<String, Piece> work) {
    var end = new HashMap<String, Integer>();
    var order = new ArrayList<String>();              // needs always stand before the piece that waits for them
    while (order.size() < work.size()) {
        int before = order.size();
        for (String n : work.keySet()) {
            var piece = work.get(n);
            if (end.containsKey(n) || !end.keySet().containsAll(piece.needs())) continue;
            int start = 0;
            for (String x : piece.needs()) start = Math.max(start, end.get(x));
            end.put(n, start + piece.weeks());
            order.add(n);
        }
        if (order.size() == before) return new Programme(null, List.of());
    }
    int last = 0;
    for (int week : end.values()) last = Math.max(last, week);
    var latest = new HashMap<String, Integer>();
    for (String n : order) latest.put(n, last);
    Collections.reverse(order);
    for (String n : order) {
        var piece = work.get(n);
        for (String x : piece.needs()) latest.put(x, Math.min(latest.get(x), latest.get(n) - piece.weeks()));
    }
    var critical = new ArrayList<String>();
    for (String n : order) {
        if (latest.get(n).equals(end.get(n))) critical.add(n);
    }
    Collections.sort(critical);
    return new Programme(last, critical);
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
        check("programme(Map.of(\"a\", new Piece(4, List.of()), \"b\", new Piece(6, List.of(\"a\")), \"c\", new Piece(9, List.of(\"a\")), \"d\", new Piece(5, List.of(\"b\")), \"e\", new Piece(3, List.of(\"c\", \"d\"))))", "(18, [a, b, d, e])", () -> programme(Map.of("a", new Piece(4, List.of()), "b", new Piece(6, List.of("a")), "c", new Piece(9, List.of("a")), "d", new Piece(5, List.of("b")), "e", new Piece(3, List.of("c", "d")))));
        check("programme(Map.of(\"end\", new Piece(1, List.of(\"x\", \"y\")), \"x\", new Piece(2, List.of()), \"y\", new Piece(2, List.of())))", "(3, [end, x, y])", () -> programme(Map.of("end", new Piece(1, List.of("x", "y")), "x", new Piece(2, List.of()), "y", new Piece(2, List.of()))));
        check("programme(Map.of(\"a\", new Piece(1, List.of(\"b\")), \"b\", new Piece(1, List.of(\"a\"))))", "(null, [])", () -> programme(Map.of("a", new Piece(1, List.of("b")), "b", new Piece(1, List.of("a")))));
        check("programme(Map.of())", "(0, [])", () -> programme(Map.of()));
    }
}
