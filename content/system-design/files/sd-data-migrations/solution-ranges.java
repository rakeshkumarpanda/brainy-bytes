// 7.4 Changing data while the system runs
// Assignment: Find the rows that differ. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-ranges.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Result(List<Integer> ids, int compared) {
    @Override public String toString() { return "(" + ids + ", " + compared + ")"; }
}

// the last test uses this: the rows from 0 up to end, without one of them
static Map<Integer, String> numbered(int end, int without) {
    Map<Integer, String> table = new HashMap<>();
    for (int n = 0; n < end; n++) if (n != without) table.put(n, "row " + n);
    return table;
}

static Result differing(Map<Integer, String> old, Map<Integer, String> fresh, int low, int high) {
    if (IntStream.range(low, high).allMatch(n -> Objects.equals(old.get(n), fresh.get(n)))) {
        return new Result(List.of(), 1);
    }
    if (high - low == 1) return new Result(List.of(low), 1);
    int middle = (low + high) / 2;
    Result left = differing(old, fresh, low, middle);
    Result right = differing(old, fresh, middle, high);
    List<Integer> ids = new ArrayList<>(left.ids());
    ids.addAll(right.ids());
    return new Result(ids, left.compared() + right.compared() + 1);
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
        check("differing(Map.of(1, \"a\"), Map.of(1, \"a\"), 0, 8)", "([], 1)", () -> differing(Map.of(1, "a"), Map.of(1, "a"), 0, 8));
        check("differing(Map.of(1, \"a\"), Map.of(1, \"b\"), 0, 8)", "([1], 7)", () -> differing(Map.of(1, "a"), Map.of(1, "b"), 0, 8));
        check("differing(Map.of(), Map.of(5, \"x\", 6, \"y\"), 0, 8)", "([5, 6], 9)", () -> differing(Map.of(), Map.of(5, "x", 6, "y"), 0, 8));
        check("differing(Map.of(3, \"a\"), Map.of(), 3, 4)", "([3], 1)", () -> differing(Map.of(3, "a"), Map.of(), 3, 4));
        check("differing(numbered(1024, -1), numbered(1024, 700), 0, 1024)", "([700], 21)", () -> differing(numbered(1024, -1), numbered(1024, 700), 0, 1024));
    }
}
