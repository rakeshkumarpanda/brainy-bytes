// 4.5 Isolation anomalies and distributed transactions
// Assignment: Could they have run one after the other. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-circle.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
/** Every letter of reads and writes is the name of a row. */
record Transaction(String reads, String writes) {}

static boolean share(String a, String b) {
    for (char row : a.toCharArray()) {
        if (b.indexOf(row) >= 0) return true;
    }
    return false;
}

static List<Integer> order(Transaction... transactions) {
    int n = transactions.length;
    List<Set<Integer>> before = new ArrayList<>();            // who must run before each one
    for (int i = 0; i < n; i++) before.add(new HashSet<>());
    for (int a = 0; a < n; a++) {
        for (int b = 0; b < n; b++) {
            if (a == b) continue;
            if (share(transactions[a].writes(), transactions[b].writes())) return null;
            if (share(transactions[a].reads(), transactions[b].writes())) before.get(b).add(a);
        }
    }
    List<Integer> result = new ArrayList<>();
    while (result.size() < n) {
        int next = 0;
        while (next < n && (result.contains(next) || !result.containsAll(before.get(next)))) next++;
        if (next == n) return null;                           // everybody waits for somebody else: a circle
        result.add(next);
    }
    return result;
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
        check("order(new Transaction(\"xy\", \"x\"), new Transaction(\"xy\", \"y\"))", "null", () -> order(new Transaction("xy", "x"), new Transaction("xy", "y")));
        check("order(new Transaction(\"y\", \"a\"), new Transaction(\"z\", \"y\"), new Transaction(\"\", \"z\"))", "[0, 1, 2]", () -> order(new Transaction("y", "a"), new Transaction("z", "y"), new Transaction("", "z")));
        check("order(new Transaction(\"\", \"z\"), new Transaction(\"z\", \"y\"), new Transaction(\"y\", \"a\"))", "[2, 1, 0]", () -> order(new Transaction("", "z"), new Transaction("z", "y"), new Transaction("y", "a")));
        check("order(new Transaction(\"a\", \"a\"), new Transaction(\"b\", \"b\"))", "[0, 1]", () -> order(new Transaction("a", "a"), new Transaction("b", "b")));
        check("order(new Transaction(\"\", \"x\"), new Transaction(\"\", \"x\"))", "null", () -> order(new Transaction("", "x"), new Transaction("", "x")));
        check("order(new Transaction(\"b\", \"a\"), new Transaction(\"c\", \"b\"), new Transaction(\"a\", \"c\"))", "null", () -> order(new Transaction("b", "a"), new Transaction("c", "b"), new Transaction("a", "c")));
    }
}
