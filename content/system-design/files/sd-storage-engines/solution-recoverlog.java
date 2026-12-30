// 3.3 Logs, LSM trees and B-trees
// Assignment: Recovery from the log. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-recoverlog.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// kind is "set" or "commit". A commit has no page and no value. A damaged entry of the log is null.
record Entry(String kind, int tx, String page, int value) {}

static Entry set(int tx, String page, int value) {
    return new Entry("set", tx, page, value);
}

static Entry commit(int tx) {
    return new Entry("commit", tx, null, 0);
}

static Map<String, Integer> recover(Map<String, Integer> disk, List<Entry> log) {
    int damaged = log.indexOf(null);
    List<Entry> whole = damaged < 0 ? log : log.subList(0, damaged);
    Set<Integer> done = new HashSet<>();
    for (Entry entry : whole) {
        if (entry.kind().equals("commit")) done.add(entry.tx());
    }
    Map<String, Integer> pages = new HashMap<>(disk);
    for (Entry entry : whole) {
        if (entry.kind().equals("set") && done.contains(entry.tx())) pages.put(entry.page(), entry.value());
    }
    return pages;
}

// writes the pages as text for the tests
static String show(Map<String, Integer> pages) {
    return new TreeMap<>(pages).toString().replace("=", ": ");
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
        check("show(recover(Map.of(\"a\", 5, \"b\", 3), Arrays.asList(set(1, \"a\", 4), set(1, \"b\", 4), commit(1))))", "{a: 4, b: 4}", () -> show(recover(Map.of("a", 5, "b", 3), Arrays.asList(set(1, "a", 4), set(1, "b", 4), commit(1)))));
        check("show(recover(Map.of(\"a\", 4, \"b\", 3), Arrays.asList(set(1, \"a\", 4), set(1, \"b\", 4), commit(1), set(2, \"a\", 1))))", "{a: 4, b: 4}", () -> show(recover(Map.of("a", 4, "b", 3), Arrays.asList(set(1, "a", 4), set(1, "b", 4), commit(1), set(2, "a", 1)))));
        check("show(recover(Map.of(\"a\", 5), Arrays.asList(set(1, \"a\", 4), null)))", "{a: 5}", () -> show(recover(Map.of("a", 5), Arrays.asList(set(1, "a", 4), null))));
        check("show(recover(Map.of(\"a\", 0), Arrays.asList(set(1, \"a\", 7), set(2, \"a\", 9), commit(2), commit(1))))", "{a: 9}", () -> show(recover(Map.of("a", 0), Arrays.asList(set(1, "a", 7), set(2, "a", 9), commit(2), commit(1)))));
        check("show(recover(Map.of(\"a\", 5), Arrays.asList(set(1, \"a\", 4), null, commit(1))))", "{a: 5}", () -> show(recover(Map.of("a", 5), Arrays.asList(set(1, "a", 4), null, commit(1)))));
    }
}
