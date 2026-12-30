// 2.6 Rate limiting and load shedding
// Assignment: Refuse the least important first. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-shedding.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Request(int level, int cost) {}      // level is the class of the task, because class is a word of Java itself

static List<Integer> shed(List<Request> requests, int capacity) {
    // your code here. The method sort of a List keeps the order of equal elements
    return List.of(-1);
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
        check("shed(List.of(new Request(1, 1), new Request(0, 1), new Request(2, 1), new Request(0, 1)), 3)", "[0, 1, 3]", () -> shed(List.of(new Request(1, 1), new Request(0, 1), new Request(2, 1), new Request(0, 1)), 3));
        check("shed(List.of(new Request(2, 5), new Request(1, 5), new Request(0, 5)), 10)", "[1, 2]", () -> shed(List.of(new Request(2, 5), new Request(1, 5), new Request(0, 5)), 10));
        check("shed(List.of(new Request(0, 8), new Request(0, 5), new Request(1, 2)), 10)", "[0, 2]", () -> shed(List.of(new Request(0, 8), new Request(0, 5), new Request(1, 2)), 10));
        check("shed(List.of(new Request(0, 1)), 0)", "[]", () -> shed(List.of(new Request(0, 1)), 0));
        check("shed(List.of(), 5)", "[]", () -> shed(List.of(), 5));
    }
}
