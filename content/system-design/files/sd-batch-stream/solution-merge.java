// 5.4 Batch and stream processing
// Assignment: A join with two fingers. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-merge.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Row(int key, String value) {}

/** Each row of the answer is a list of the key, the left value and the right value: List.of(1, "a", "x") */
static List<List<Object>> mergeJoin(List<Row> left, List<Row> right) {
    List<List<Object>> result = new ArrayList<>();
    int i = 0, j = 0;
    while (i < left.size() && j < right.size()) {
        int key = left.get(i).key();
        if (key < right.get(j).key()) {
            i++;
        } else if (key > right.get(j).key()) {
            j++;
        } else {
            List<String> group = new ArrayList<>();
            while (j < right.size() && right.get(j).key() == key) group.add(right.get(j++).value());
            while (i < left.size() && left.get(i).key() == key) {
                String mine = left.get(i++).value();
                for (String value : group) result.add(List.of(key, mine, value));
            }
        }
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
        check("mergeJoin(List.of(new Row(1, \"a\"), new Row(2, \"b\")), List.of(new Row(1, \"x\"), new Row(3, \"z\")))", "[[1, a, x]]", () -> mergeJoin(List.of(new Row(1, "a"), new Row(2, "b")), List.of(new Row(1, "x"), new Row(3, "z"))));
        check("mergeJoin(List.of(new Row(1, \"a\"), new Row(1, \"b\")), List.of(new Row(1, \"x\"), new Row(1, \"y\")))", "[[1, a, x], [1, a, y], [1, b, x], [1, b, y]]", () -> mergeJoin(List.of(new Row(1, "a"), new Row(1, "b")), List.of(new Row(1, "x"), new Row(1, "y"))));
        check("mergeJoin(List.of(new Row(2, \"a\")), List.of(new Row(1, \"x\"), new Row(2, \"y\"), new Row(2, \"z\"), new Row(5, \"q\")))", "[[2, a, y], [2, a, z]]", () -> mergeJoin(List.of(new Row(2, "a")), List.of(new Row(1, "x"), new Row(2, "y"), new Row(2, "z"), new Row(5, "q"))));
        check("mergeJoin(List.of(), List.of(new Row(1, \"x\")))", "[]", () -> mergeJoin(List.of(), List.of(new Row(1, "x"))));
        check("mergeJoin(List.of(new Row(1, \"a\"), new Row(3, \"c\"), new Row(3, \"d\")), List.of(new Row(2, \"x\"), new Row(3, \"y\")))", "[[3, c, y], [3, d, y]]", () -> mergeJoin(List.of(new Row(1, "a"), new Row(3, "c"), new Row(3, "d")), List.of(new Row(2, "x"), new Row(3, "y"))));
    }
}
