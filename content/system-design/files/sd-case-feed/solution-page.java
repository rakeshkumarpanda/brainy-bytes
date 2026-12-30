// 8.2 News feed and notifications
// Assignment: A page out of sorted lists. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-page.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// before and bookmark are null where the task says None
record Page(List<Integer> posts, Integer bookmark) {
    @Override public String toString() { return "(" + posts + ", " + bookmark + ")"; }
}

static Page page(List<List<Integer>> lists, int size, Integer before) {
    PriorityQueue<Integer> queue = new PriorityQueue<>(Comparator.reverseOrder());      // the largest number first
    for (List<Integer> list : lists) queue.addAll(list);
    List<Integer> out = new ArrayList<>();
    Integer last = null;
    while (!queue.isEmpty()) {
        int n = queue.poll();
        if (before != null && n >= before) continue;
        if (last != null && n == last) continue;
        if (out.size() == size) return new Page(out, last);
        out.add(n);
        last = n;
    }
    return new Page(out, null);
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
        check("page(List.of(List.of(98, 91, 80), List.of(95, 90), List.of(99, 70)), 4, null)", "([99, 98, 95, 91], 91)", () -> page(List.of(List.of(98, 91, 80), List.of(95, 90), List.of(99, 70)), 4, null));
        check("page(List.of(List.of(98, 91, 80), List.of(95, 90), List.of(99, 70)), 4, 91)", "([90, 80, 70], null)", () -> page(List.of(List.of(98, 91, 80), List.of(95, 90), List.of(99, 70)), 4, 91));
        check("page(List.of(List.of(5, 4, 3), List.of(5, 4)), 2, null)", "([5, 4], 4)", () -> page(List.of(List.of(5, 4, 3), List.of(5, 4)), 2, null));
        check("page(List.of(List.of(5, 4), List.of(5, 4)), 2, null)", "([5, 4], null)", () -> page(List.of(List.of(5, 4), List.of(5, 4)), 2, null));
        check("page(List.of(), 3, null)", "([], null)", () -> page(List.of(), 3, null));
    }
}
