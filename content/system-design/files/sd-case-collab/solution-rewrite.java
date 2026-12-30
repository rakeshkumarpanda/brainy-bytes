// 8.4 Collaborative editing and offline sync
// Assignment: A deletion that was split. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-rewrite.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Range(int start, int length) {
    @Override public String toString() { return "(" + start + ", " + length + ")"; }
}

static List<Range> rewrite(int start, int length, int q, int n) {
    if (q <= start) return List.of(new Range(start + n, length));
    if (q >= start + length) return List.of(new Range(start, length));
    int left = q - start;
    return List.of(new Range(start, left), new Range(start + n, length - left));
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
        check("rewrite(5, 3, 2, 4)", "[(9, 3)]", () -> rewrite(5, 3, 2, 4));
        check("rewrite(5, 3, 8, 4)", "[(5, 3)]", () -> rewrite(5, 3, 8, 4));
        check("rewrite(5, 3, 5, 1)", "[(6, 3)]", () -> rewrite(5, 3, 5, 1));
        check("rewrite(5, 3, 6, 2)", "[(5, 1), (7, 2)]", () -> rewrite(5, 3, 6, 2));
        check("rewrite(0, 10, 9, 1)", "[(0, 9), (1, 1)]", () -> rewrite(0, 10, 9, 1));
    }
}
