// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: A budget with loans. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-loans.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// kind is "ask" or "done"
record Event(String kind, String id, int tokens) {}

static List<Object> budget(int limit, List<Event> events) {
    int used = 0, lent = 0;
    Map<String, Integer> loans = new HashMap<>();
    List<String> passed = new ArrayList<>();
    for (Event e : events) {
        if (e.kind().equals("ask")) {
            if (used + lent + e.tokens() <= limit) {
                loans.put(e.id(), e.tokens());
                lent += e.tokens();
                passed.add(e.id());
            }
        } else if (loans.containsKey(e.id())) {
            lent -= loans.remove(e.id());
            used += e.tokens();
        }
    }
    return List.of(passed, used, lent);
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
        check("budget(100, List.of(new Event(\"ask\", \"a\", 60), new Event(\"ask\", \"b\", 60), new Event(\"done\", \"a\", 30), new Event(\"ask\", \"c\", 60)))", "[[a, c], 30, 60]", () -> budget(100, List.of(new Event("ask", "a", 60), new Event("ask", "b", 60), new Event("done", "a", 30), new Event("ask", "c", 60))));
        check("budget(100, List.of(new Event(\"ask\", \"a\", 100), new Event(\"done\", \"a\", 10), new Event(\"done\", \"a\", 10)))", "[[a], 10, 0]", () -> budget(100, List.of(new Event("ask", "a", 100), new Event("done", "a", 10), new Event("done", "a", 10))));
        check("budget(50, List.of(new Event(\"ask\", \"a\", 51), new Event(\"done\", \"a\", 40)))", "[[], 0, 0]", () -> budget(50, List.of(new Event("ask", "a", 51), new Event("done", "a", 40))));
        check("budget(10, List.of())", "[[], 0, 0]", () -> budget(10, List.of()));
    }
}
