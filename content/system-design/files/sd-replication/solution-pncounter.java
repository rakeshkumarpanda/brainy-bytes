// 3.5 Replication
// Assignment: A counter that can be merged. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-pncounter.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// Each map goes from the name of a device to a number. The tests print a state with toString.
record State(Map<String, Integer> plus, Map<String, Integer> minus) {
    public String toString() {
        return List.of(new TreeMap<>(plus), new TreeMap<>(minus)).toString().replace("=", ": ");
    }
}

static State change(State state, String me, int n) {
    Map<String, Integer> plus = new TreeMap<>(state.plus()), minus = new TreeMap<>(state.minus());
    if (n > 0) plus.merge(me, n, Integer::sum);
    if (n < 0) minus.merge(me, -n, Integer::sum);
    return new State(plus, minus);
}

static Map<String, Integer> larger(Map<String, Integer> x, Map<String, Integer> y) {
    Map<String, Integer> all = new TreeMap<>(x);
    y.forEach((device, n) -> all.merge(device, n, Math::max));
    return all;
}

static State merge(State a, State b) {
    return new State(larger(a.plus(), b.plus()), larger(a.minus(), b.minus()));
}

static int sum(Map<String, Integer> counts) {
    return counts.values().stream().mapToInt(Integer::intValue).sum();
}

static int value(State state) {
    return sum(state.plus()) - sum(state.minus());
}

// The last test uses this: it calls change and then returns the old state.
static State oldAfterChange(State state, String me, int n) {
    change(state, me, n);
    return state;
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
        check("value(change(new State(Map.of(), Map.of()), \"a\", 5))", "5", () -> value(change(new State(Map.of(), Map.of()), "a", 5)));
        check("value(change(change(new State(Map.of(), Map.of()), \"a\", 5), \"a\", -7))", "-2", () -> value(change(change(new State(Map.of(), Map.of()), "a", 5), "a", -7)));
        check("merge(new State(Map.of(\"a\", 5), Map.of()), new State(Map.of(\"a\", 3, \"b\", 2), Map.of(\"a\", 1)))", "[{a: 5, b: 2}, {a: 1}]", () -> merge(new State(Map.of("a", 5), Map.of()), new State(Map.of("a", 3, "b", 2), Map.of("a", 1))));
        check("value(merge(merge(new State(Map.of(\"a\", 5), Map.of()), new State(Map.of(\"b\", 2), Map.of(\"b\", 1))), new State(Map.of(\"b\", 2), Map.of(\"b\", 1))))", "6", () -> value(merge(merge(new State(Map.of("a", 5), Map.of()), new State(Map.of("b", 2), Map.of("b", 1))), new State(Map.of("b", 2), Map.of("b", 1)))));
        check("oldAfterChange(new State(new HashMap<>(Map.of(\"a\", 1)), new HashMap<>()), \"a\", 1)", "[{a: 1}, {}]", () -> oldAfterChange(new State(new HashMap<>(Map.of("a", 1)), new HashMap<>()), "a", 1));
    }
}
