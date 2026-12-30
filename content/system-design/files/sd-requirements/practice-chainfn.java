// 1.4 Requirements, availability and scalability
// Assignment: Availability of a chain with copies. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-chainfn.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Part(double a, int copies) {}

static double chain(List<Part> parts) {
    // your code here. Math.round(x * 1_000_000) / 1_000_000.0 leaves 6 decimals
    return 0;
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
        check("chain(List.of(new Part(0.999, 1), new Part(0.999, 1), new Part(0.999, 1)))", "0.997003", () -> chain(List.of(new Part(0.999, 1), new Part(0.999, 1), new Part(0.999, 1))));
        check("chain(List.of(new Part(0.99, 2)))", "0.9999", () -> chain(List.of(new Part(0.99, 2))));
        check("chain(List.of(new Part(0.999, 2), new Part(0.9, 1)))", "0.899999", () -> chain(List.of(new Part(0.999, 2), new Part(0.9, 1))));
        check("chain(List.of())", "1.0", () -> chain(List.of()));
    }
}
