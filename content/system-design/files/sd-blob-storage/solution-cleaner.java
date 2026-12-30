// 2.4 Object and blob storage
// Assignment: Find orphans and broken rows. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-cleaner.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Row(String state, int time) {}

static List<List<String>> audit(Map<String, Row> rows, Map<String, Integer> objects, int now) {
    List<String> remove = new ArrayList<>();
    for (String key : objects.keySet()) {
        Row row = rows.get(key);
        if (row != null) {
            if (row.state().equals("deleted")) remove.add(key);
        } else if (now - objects.get(key) > 24) {
            remove.add(key);
        }
    }
    List<String> report = new ArrayList<>();
    for (String key : rows.keySet()) {
        if (rows.get(key).state().equals("ready") && !objects.containsKey(key)) report.add(key);
    }
    Collections.sort(remove);
    Collections.sort(report);
    return List.of(remove, report);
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
        check("audit(Map.of(\"a\", new Row(\"ready\", 0), \"b\", new Row(\"ready\", 0)), Map.of(\"a\", 1), 50)", "[[], [b]]", () -> audit(Map.of("a", new Row("ready", 0), "b", new Row("ready", 0)), Map.of("a", 1), 50));
        check("audit(Map.of(), Map.of(\"x\", 10, \"y\", 40), 50)", "[[x], []]", () -> audit(Map.of(), Map.of("x", 10, "y", 40), 50));
        check("audit(Map.of(\"d\", new Row(\"deleted\", 45)), Map.of(\"d\", 1), 50)", "[[d], []]", () -> audit(Map.of("d", new Row("deleted", 45)), Map.of("d", 1), 50));
        check("audit(Map.of(\"w\", new Row(\"waiting\", 49)), Map.of(), 50)", "[[], []]", () -> audit(Map.of("w", new Row("waiting", 49)), Map.of(), 50));
    }
}
