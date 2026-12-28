// 3.1 Database basics for design
// Assignment: Transfers that happen completely or not at all. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-batchtransfer.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Transfer(String source, String target, int amount) {}

// The result: the final accounts, and true or false for every transaction. The tests print it with toString.
record Result(Map<String, Integer> accounts, List<Boolean> done) {
    public String toString() {
        return "(" + new TreeMap<>(accounts).toString().replace("=", ": ") + ", " + done + ")";
    }
}

static Result runBatch(Map<String, Integer> accounts, List<List<Transfer>> transactions) {
    Map<String, Integer> state = new HashMap<>(accounts);
    List<Boolean> done = new ArrayList<>();
    for (List<Transfer> transfers : transactions) {
        Map<String, Integer> draft = new HashMap<>(state);
        boolean ok = true;
        for (Transfer t : transfers) {
            if (!draft.containsKey(t.source()) || !draft.containsKey(t.target()) || draft.get(t.source()) < t.amount()) {
                ok = false;
                break;
            }
            draft.put(t.source(), draft.get(t.source()) - t.amount());
            draft.put(t.target(), draft.get(t.target()) + t.amount());
        }
        if (ok) state = draft;
        done.add(ok);
    }
    return new Result(state, done);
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
        check("runBatch(Map.of(\"a\", 100, \"b\", 0), List.of(List.of(new Transfer(\"a\", \"b\", 60)), List.of(new Transfer(\"a\", \"b\", 60))))", "({a: 40, b: 60}, [true, false])", () -> runBatch(Map.of("a", 100, "b", 0), List.of(List.of(new Transfer("a", "b", 60)), List.of(new Transfer("a", "b", 60)))));
        check("runBatch(Map.of(\"a\", 100, \"b\", 0, \"c\", 0), List.of(List.of(new Transfer(\"a\", \"b\", 50), new Transfer(\"b\", \"c\", 70)), List.of(new Transfer(\"a\", \"c\", 10))))", "({a: 90, b: 0, c: 10}, [false, true])", () -> runBatch(Map.of("a", 100, "b", 0, "c", 0), List.of(List.of(new Transfer("a", "b", 50), new Transfer("b", "c", 70)), List.of(new Transfer("a", "c", 10)))));
        check("runBatch(Map.of(\"a\", 5), List.of(List.of(new Transfer(\"a\", \"x\", 1))))", "({a: 5}, [false])", () -> runBatch(Map.of("a", 5), List.of(List.of(new Transfer("a", "x", 1)))));
        check("runBatch(Map.of(\"a\", 5), List.of())", "({a: 5}, [])", () -> runBatch(Map.of("a", 5), List.of()));
    }
}
