// 7.2 SLOs, incidents and postmortems
// Assignment: Refuse the old plan. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-plans.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Write(int plan, String action) {}

// the active plan and the sorted list of the deleted ones
record Result(int active, List<Integer> deleted) {
    @Override public String toString() { return "(" + active + ", " + deleted + ")"; }
}

static Result apply(List<Write> writes) {
    int active = 0;
    Set<Integer> known = new HashSet<>();
    Set<Integer> deleted = new TreeSet<>();           // a TreeSet keeps its numbers sorted
    for (Write write : writes) {
        if (write.action().equals("set")) {
            known.add(write.plan());
            active = Math.max(active, write.plan());
        } else {
            for (int plan : List.copyOf(known)) {
                if (plan < write.plan() && plan != active) {
                    known.remove(plan);
                    deleted.add(plan);
                }
            }
        }
    }
    return new Result(active, new ArrayList<>(deleted));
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
        check("apply(List.of(new Write(1, \"set\"), new Write(4, \"set\"), new Write(2, \"set\"), new Write(4, \"clean\")))", "(4, [1, 2])", () -> apply(List.of(new Write(1, "set"), new Write(4, "set"), new Write(2, "set"), new Write(4, "clean"))));
        check("apply(List.of(new Write(1, \"set\"), new Write(3, \"clean\")))", "(1, [])", () -> apply(List.of(new Write(1, "set"), new Write(3, "clean"))));
        check("apply(List.of(new Write(2, \"set\"), new Write(1, \"set\")))", "(2, [])", () -> apply(List.of(new Write(2, "set"), new Write(1, "set"))));
        check("apply(List.of())", "(0, [])", () -> apply(List.of()));
        check("apply(List.of(new Write(1, \"set\"), new Write(2, \"set\"), new Write(3, \"set\"), new Write(3, \"clean\"), new Write(5, \"set\"), new Write(5, \"clean\")))", "(5, [1, 2, 3])", () -> apply(List.of(new Write(1, "set"), new Write(2, "set"), new Write(3, "set"), new Write(3, "clean"), new Write(5, "set"), new Write(5, "clean"))));
    }
}
