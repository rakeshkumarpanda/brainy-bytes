// 7.6 Containers and Kubernetes from zero
// Assignment: A scheduler in ten lines. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-place.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
/** Use null for a pod without a place. */
static List<Integer> place(List<Integer> nodes, List<Integer> pods) {
    var free = new ArrayList<>(nodes);
    var result = new ArrayList<Integer>();
    for (int need : pods) {
        int best = free.isEmpty() ? -1 : free.indexOf(Collections.max(free));     // the first of equal machines
        if (best == -1 || free.get(best) < need) {
            result.add(null);
        } else {
            free.set(best, free.get(best) - need);
            result.add(best);
        }
    }
    return result;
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
        check("place(List.of(4000, 4000), List.of(1000, 1000, 3000, 3000))", "[0, 1, 0, 1]", () -> place(List.of(4000, 4000), List.of(1000, 1000, 3000, 3000)));
        check("place(List.of(4000, 4000, 4000), List.of(1000, 1500, 1000, 1000, 1500, 1000, 3000))", "[0, 1, 2, 0, 2, 1, null]", () -> place(List.of(4000, 4000, 4000), List.of(1000, 1500, 1000, 1000, 1500, 1000, 3000)));
        check("place(List.of(), List.of(100))", "[null]", () -> place(List.of(), List.of(100)));
        check("place(List.of(500), List.of(500, 1))", "[0, null]", () -> place(List.of(500), List.of(500, 1)));
    }
}
