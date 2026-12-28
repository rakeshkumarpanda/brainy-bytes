// 2.4 Object and blob storage
// Assignment: Plan the parts of an upload. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-planparts.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<List<Integer>> plan(int size, int wanted, List<Integer> done) {
    // your code here. One missing part is List.of(number, start, length)
    return List.of(List.of(0, 0, 0));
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
        check("plan(22, 10, List.of())", "[[1, 0, 10], [2, 10, 10], [3, 20, 2]]", () -> plan(22, 10, List.of()));
        check("plan(22, 10, List.of(1, 3))", "[[2, 10, 10]]", () -> plan(22, 10, List.of(1, 3)));
        check("plan(12, 1, List.of())", "[[1, 0, 5], [2, 5, 5], [3, 10, 2]]", () -> plan(12, 1, List.of()));
        check("plan(200000, 5, IntStream.rangeClosed(2, 10000).boxed().toList())", "[[1, 0, 20]]", () -> plan(200000, 5, IntStream.rangeClosed(2, 10000).boxed().toList()));
        check("plan(10, 5, List.of(1, 2))", "[]", () -> plan(10, 5, List.of(1, 2)));
    }
}
