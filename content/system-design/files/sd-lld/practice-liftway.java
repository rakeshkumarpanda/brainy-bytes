// 8.14 The low level design round
// Assignment: Which floors does the lift visit?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-liftway.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<Object> visits(int floor, List<Integer> calls) {
    // your code here. Return List.of(order, way)
    return List.of(List.of(), -1);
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
        check("visits(3, List.of(5, 2, 8, 1))", "[[2, 1, 5, 8], 9]", () -> visits(3, List.of(5, 2, 8, 1)));
        check("visits(4, List.of(7, 1, 5))", "[[5, 7, 1], 9]", () -> visits(4, List.of(7, 1, 5)));
        check("visits(5, List.of(6, 4, 5, 6))", "[[5, 4, 6], 3]", () -> visits(5, List.of(6, 4, 5, 6)));
        check("visits(2, List.of())", "[[], 0]", () -> visits(2, List.of()));
    }
}
