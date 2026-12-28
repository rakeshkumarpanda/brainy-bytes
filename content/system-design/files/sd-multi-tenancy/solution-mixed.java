// 6.5 Multi-tenancy: many customers on one system
// Assignment: Which keys mix customers?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-mixed.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Entry(String tenant, String action, String key) {}

static List<String> mixed(List<Entry> log) {
    Map<String, String> last = new HashMap<>();
    TreeSet<String> bad = new TreeSet<>();                // sorted, and each key once
    for (Entry e : log) {
        if (e.action().equals("set")) last.put(e.key(), e.tenant());
        else if (last.containsKey(e.key()) && !last.get(e.key()).equals(e.tenant())) bad.add(e.key());
    }
    return new ArrayList<>(bad);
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
        check("mixed(List.of(new Entry(\"north\", \"set\", \"total\"), new Entry(\"south\", \"get\", \"total\")))", "[total]", () -> mixed(List.of(new Entry("north", "set", "total"), new Entry("south", "get", "total"))));
        check("mixed(List.of(new Entry(\"north\", \"set\", \"n:total\"), new Entry(\"south\", \"set\", \"s:total\"), new Entry(\"north\", \"get\", \"n:total\"), new Entry(\"south\", \"get\", \"s:total\")))", "[]", () -> mixed(List.of(new Entry("north", "set", "n:total"), new Entry("south", "set", "s:total"), new Entry("north", "get", "n:total"), new Entry("south", "get", "s:total"))));
        check("mixed(List.of(new Entry(\"north\", \"set\", \"a\"), new Entry(\"south\", \"set\", \"a\"), new Entry(\"south\", \"get\", \"a\")))", "[]", () -> mixed(List.of(new Entry("north", "set", "a"), new Entry("south", "set", "a"), new Entry("south", "get", "a"))));
        check("mixed(List.of(new Entry(\"north\", \"set\", \"b\"), new Entry(\"south\", \"set\", \"b\"), new Entry(\"north\", \"get\", \"b\"), new Entry(\"south\", \"get\", \"c\"), new Entry(\"x\", \"set\", \"a\"), new Entry(\"y\", \"get\", \"a\"), new Entry(\"y\", \"get\", \"a\")))", "[a, b]", () -> mixed(List.of(new Entry("north", "set", "b"), new Entry("south", "set", "b"), new Entry("north", "get", "b"), new Entry("south", "get", "c"), new Entry("x", "set", "a"), new Entry("y", "get", "a"), new Entry("y", "get", "a"))));
        check("mixed(List.of())", "[]", () -> mixed(List.of()));
    }
}
