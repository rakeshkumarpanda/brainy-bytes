// 2.7 Search and typeahead
// Assignment: Merge the hits of the shards, with a bookmark. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-mergetask.java (Java 21 or newer).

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
    // your code here. after is null for the first page
    return List.of(new Hit(0, 0));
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
