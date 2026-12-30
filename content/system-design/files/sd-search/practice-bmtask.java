// 2.7 Search and typeahead
// Assignment: Write BM25 and sort the pages. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-bmtask.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Hit(int page, double score) {
    // The tests compare this text. You do not have to change it.
    public String toString() {
        return "(" + page + ", " + score + ")";
    }
}

static List<Hit> search(List<String> pages, String question, double k1, double b) {
    // your code here. Math.round(score * 1000) / 1000.0 leaves 3 digits
    return List.of(new Hit(-1, 0));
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
        check("search(List.of(\"red teapot\", \"teapot with red lid and cup\", \"red red red scarf\", \"green tea for two\"), \"red teapot\", 1.2, 0.75)", "[(0, 1.32), (1, 0.872), (2, 0.56)]", () -> search(List.of("red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"), "red teapot", 1.2, 0.75));
        check("search(List.of(\"a b\", \"a b\"), \"b b\", 1.2, 0.75)", "[(0, 0.182), (1, 0.182)]", () -> search(List.of("a b", "a b"), "b b", 1.2, 0.75));
        check("search(List.of(\"a a a\", \"a b c\"), \"a\", 0, 0.75)", "[(0, 0.182), (1, 0.182)]", () -> search(List.of("a a a", "a b c"), "a", 0, 0.75));
        check("search(List.of(\"x y\"), \"z\", 1.2, 0.75)", "[]", () -> search(List.of("x y"), "z", 1.2, 0.75));
        check("search(List.of(), \"red\", 1.2, 0.75)", "[]", () -> search(List.of(), "red", 1.2, 0.75));
    }
}
