// 5.3 Sagas, durable execution, event sourcing and CQRS
// Assignment: Replay a journal. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-replay.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
/** The answer: the calls, the new journal and the word for the end. toString writes it as the tests print it. */
record Result(List<String> calls, Map<Integer, String> journal, String end) {
    public String toString() {
        return "(" + calls + ", " + journal.toString().replace("=", ": ") + ", " + end + ")";
    }
}

/** crash is 0 when the worker does not die. */
static Result run(List<String> program, Map<Integer, String> journal, int crash) {
    List<String> calls = new ArrayList<>();
    Map<Integer, String> notes = new TreeMap<>(journal);
    int nr = 0;
    for (String name : program) {
        nr++;
        if (notes.containsKey(nr)) {
            if (!notes.get(nr).equals(name)) return new Result(calls, notes, "mismatch");
            continue;
        }
        calls.add(name);
        if (nr == crash) return new Result(calls, notes, "dead");
        notes.put(nr, name);
    }
    return new Result(calls, notes, "done");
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
        check("run(List.of(\"a\", \"b\"), Map.of(), 0)", "([a, b], {1: a, 2: b}, done)", () -> run(List.of("a", "b"), Map.of(), 0));
        check("run(List.of(\"a\", \"b\", \"c\"), Map.of(), 2)", "([a, b], {1: a}, dead)", () -> run(List.of("a", "b", "c"), Map.of(), 2));
        check("run(List.of(\"a\", \"b\", \"c\"), Map.of(1, \"a\"), 0)", "([b, c], {1: a, 2: b, 3: c}, done)", () -> run(List.of("a", "b", "c"), Map.of(1, "a"), 0));
        check("run(List.of(\"x\", \"a\", \"b\"), Map.of(1, \"a\"), 0)", "([], {1: a}, mismatch)", () -> run(List.of("x", "a", "b"), Map.of(1, "a"), 0));
        check("run(List.of(\"a\", \"b\"), Map.of(1, \"a\", 2, \"b\"), 1)", "([], {1: a, 2: b}, done)", () -> run(List.of("a", "b"), Map.of(1, "a", 2, "b"), 1));
    }
}
