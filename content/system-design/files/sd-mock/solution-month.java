// 8.16 Mock interviews and the final exam
// Assignment: Close the month. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-month.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Report(String id, String customer, int month, int calls, int late) {}

record Bill(String customer, int month, int calls) {
    public String toString() {
        return "[" + customer + ", " + month + ", " + calls + "]";
    }
}

static List<Bill> bills(List<Report> reports, int wait) {
    var seen = new HashSet<String>();
    var sums = new TreeMap<String, Map<Integer, Integer>>();         // customer -> month -> calls, both sorted
    for (var r : reports) {
        if (!seen.add(r.id())) continue;
        int month = r.late() <= wait ? r.month() : r.month() + 1;
        sums.computeIfAbsent(r.customer(), c -> new TreeMap<>()).merge(month, r.calls(), Integer::sum);
    }
    var bills = new ArrayList<Bill>();
    sums.forEach((customer, months) -> months.forEach((month, calls) -> bills.add(new Bill(customer, month, calls))));
    return bills;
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
        check("bills(List.of(new Report(\"a\", \"Kaya\", 3, 500, 0), new Report(\"a\", \"Kaya\", 3, 500, 1), new Report(\"b\", \"Kaya\", 3, 200, 9)), 3)", "[[Kaya, 3, 500], [Kaya, 4, 200]]", () -> bills(List.of(new Report("a", "Kaya", 3, 500, 0), new Report("a", "Kaya", 3, 500, 1), new Report("b", "Kaya", 3, 200, 9)), 3));
        check("bills(List.of(new Report(\"a\", \"Kaya\", 3, 500, 2), new Report(\"b\", \"Ortiz\", 3, 100, 0), new Report(\"c\", \"Kaya\", 4, 50, 0)), 3)", "[[Kaya, 3, 500], [Kaya, 4, 50], [Ortiz, 3, 100]]", () -> bills(List.of(new Report("a", "Kaya", 3, 500, 2), new Report("b", "Ortiz", 3, 100, 0), new Report("c", "Kaya", 4, 50, 0)), 3));
        check("bills(List.of(new Report(\"a\", \"Kaya\", 3, 500, 5), new Report(\"b\", \"Kaya\", 4, 70, 0)), 0)", "[[Kaya, 4, 570]]", () -> bills(List.of(new Report("a", "Kaya", 3, 500, 5), new Report("b", "Kaya", 4, 70, 0)), 0));
        check("bills(List.of(), 3)", "[]", () -> bills(List.of(), 3));
    }
}
