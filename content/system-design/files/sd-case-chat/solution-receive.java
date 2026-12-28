// 8.3 Chat and presence
// Assignment: A phone that notices holes. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-receive.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Result(List<Integer> shown, int have, List<Integer> missing) {
    @Override public String toString() { return "(" + shown + ", " + have + ", " + missing + ")"; }
}

static Result receive(int have, List<Integer> incoming) {
    TreeSet<Integer> waiting = new TreeSet<>();
    List<Integer> shown = new ArrayList<>();
    for (int n : incoming) {
        if (n > have) waiting.add(n);               // a set keeps a double only once
        while (waiting.remove(have + 1)) {          // true if the next number was there
            have++;
            shown.add(have);
        }
    }
    List<Integer> missing = new ArrayList<>();
    int top = waiting.isEmpty() ? have : waiting.last();
    for (int n = have + 1; n < top; n++) {
        if (!waiting.contains(n)) missing.add(n);
    }
    return new Result(shown, have, missing);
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
        check("receive(50, List.of(51, 52, 53))", "([51, 52, 53], 53, [])", () -> receive(50, List.of(51, 52, 53)));
        check("receive(50, List.of(52, 51, 52, 54))", "([51, 52], 52, [53])", () -> receive(50, List.of(52, 51, 52, 54)));
        check("receive(50, List.of(49, 50))", "([], 50, [])", () -> receive(50, List.of(49, 50)));
        check("receive(0, List.of(3, 2, 5))", "([], 0, [1, 4])", () -> receive(0, List.of(3, 2, 5)));
        check("receive(0, List.of(3, 2, 1))", "([1, 2, 3], 3, [])", () -> receive(0, List.of(3, 2, 1)));
    }
}
