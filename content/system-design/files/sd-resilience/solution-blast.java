// 6.7 Resilience: when the neighbours are in trouble
// Assignment: Who goes down with him. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-blast.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
/** The three lists of the result. */
record Blast(List<String> down, List<String> part, List<String> fine) {
    public String toString() { return "{down: " + down + ", part: " + part + ", fine: " + fine + "}"; }
}

static Blast blast(Map<String, List<Integer>> hands, String bad) {
    Set<Integer> dead = new HashSet<>(hands.get(bad));
    Blast out = new Blast(new ArrayList<>(), new ArrayList<>(), new ArrayList<>());
    for (String name : new TreeSet<>(hands.keySet())) {
        if (name.equals(bad)) continue;
        List<Integer> hand = hands.get(name);
        if (dead.containsAll(hand)) out.down().add(name);
        else if (Collections.disjoint(dead, hand)) out.fine().add(name);
        else out.part().add(name);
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
        check("blast(Map.of(\"a\", List.of(1, 4), \"b\", List.of(1, 2), \"c\", List.of(4, 1), \"d\", List.of(5, 6)), \"a\")", "{down: [c], part: [b], fine: [d]}", () -> blast(Map.of("a", List.of(1, 4), "b", List.of(1, 2), "c", List.of(4, 1), "d", List.of(5, 6)), "a"));
        check("blast(Map.of(\"a\", List.of(1, 2), \"b\", List.of(1, 2), \"c\", List.of(3, 4), \"d\", List.of(3, 4)), \"c\")", "{down: [d], part: [], fine: [a, b]}", () -> blast(Map.of("a", List.of(1, 2), "b", List.of(1, 2), "c", List.of(3, 4), "d", List.of(3, 4)), "c"));
        check("blast(Map.of(\"a\", List.of(1)), \"a\")", "{down: [], part: [], fine: []}", () -> blast(Map.of("a", List.of(1)), "a"));
    }
}
