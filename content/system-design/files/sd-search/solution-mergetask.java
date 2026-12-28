// 2.7 Search and typeahead
// Assignment: Merge the hits of the shards, with a bookmark. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-mergetask.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Hit(int score, int page) {
    // The tests compare this text. You do not have to change it.
    public String toString() {
        return "(" + score + ", " + page + ")";
    }
}

static List<Hit> nextPage(List<List<Hit>> shards, int size, Hit after) {
    // negative: a stands before b, positive: a stands behind b
    Comparator<Hit> order = (a, b) -> a.score() != b.score() ? b.score() - a.score() : a.page() - b.page();
    List<Hit> sent = new ArrayList<>();
    for (List<Hit> hits : shards) {
        int taken = 0;
        for (Hit hit : hits) {
            if (taken == size) break;
            if (after == null || order.compare(hit, after) > 0) {
                sent.add(hit);
                taken++;
            }
        }
    }
    sent.sort(order);
    return sent.subList(0, Math.min(size, sent.size()));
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
        check("nextPage(List.of(List.of(new Hit(9, 1), new Hit(5, 4)), List.of(new Hit(8, 2), new Hit(7, 3))), 2, null)", "[(9, 1), (8, 2)]", () -> nextPage(List.of(List.of(new Hit(9, 1), new Hit(5, 4)), List.of(new Hit(8, 2), new Hit(7, 3))), 2, null));
        check("nextPage(List.of(List.of(new Hit(9, 1), new Hit(5, 4)), List.of(new Hit(8, 2), new Hit(7, 3))), 2, new Hit(8, 2))", "[(7, 3), (5, 4)]", () -> nextPage(List.of(List.of(new Hit(9, 1), new Hit(5, 4)), List.of(new Hit(8, 2), new Hit(7, 3))), 2, new Hit(8, 2)));
        check("nextPage(List.of(List.of(new Hit(5, 1), new Hit(5, 3)), List.of(new Hit(5, 2), new Hit(4, 9))), 2, new Hit(5, 1))", "[(5, 2), (5, 3)]", () -> nextPage(List.of(List.of(new Hit(5, 1), new Hit(5, 3)), List.of(new Hit(5, 2), new Hit(4, 9))), 2, new Hit(5, 1)));
        check("nextPage(List.of(List.of(), List.of(new Hit(1, 7))), 5, null)", "[(1, 7)]", () -> nextPage(List.of(List.of(), List.of(new Hit(1, 7))), 5, null));
        check("nextPage(List.of(List.of(new Hit(3, 1))), 2, new Hit(3, 1))", "[]", () -> nextPage(List.of(List.of(new Hit(3, 1))), 2, new Hit(3, 1)));
    }
}
