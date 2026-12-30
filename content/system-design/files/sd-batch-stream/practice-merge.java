// 5.4 Batch and stream processing
// Assignment: A join with two fingers. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-merge.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Row(int key, String value) {}

/** Each row of the answer is a list of the key, the left value and the right value: List.of(1, "a", "x") */
static List<List<Object>> mergeJoin(List<Row> left, List<Row> right) {
    // your code here
    return List.of();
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
        check("mergeJoin(List.of(new Row(1, \"a\"), new Row(2, \"b\")), List.of(new Row(1, \"x\"), new Row(3, \"z\")))", "[[1, a, x]]", () -> mergeJoin(List.of(new Row(1, "a"), new Row(2, "b")), List.of(new Row(1, "x"), new Row(3, "z"))));
        check("mergeJoin(List.of(new Row(1, \"a\"), new Row(1, \"b\")), List.of(new Row(1, \"x\"), new Row(1, \"y\")))", "[[1, a, x], [1, a, y], [1, b, x], [1, b, y]]", () -> mergeJoin(List.of(new Row(1, "a"), new Row(1, "b")), List.of(new Row(1, "x"), new Row(1, "y"))));
        check("mergeJoin(List.of(new Row(2, \"a\")), List.of(new Row(1, \"x\"), new Row(2, \"y\"), new Row(2, \"z\"), new Row(5, \"q\")))", "[[2, a, y], [2, a, z]]", () -> mergeJoin(List.of(new Row(2, "a")), List.of(new Row(1, "x"), new Row(2, "y"), new Row(2, "z"), new Row(5, "q"))));
        check("mergeJoin(List.of(), List.of(new Row(1, \"x\")))", "[]", () -> mergeJoin(List.of(), List.of(new Row(1, "x"))));
        check("mergeJoin(List.of(new Row(1, \"a\"), new Row(3, \"c\"), new Row(3, \"d\")), List.of(new Row(2, \"x\"), new Row(3, \"y\")))", "[[3, c, y], [3, d, y]]", () -> mergeJoin(List.of(new Row(1, "a"), new Row(3, "c"), new Row(3, "d")), List.of(new Row(2, "x"), new Row(3, "y"))));
    }
}
