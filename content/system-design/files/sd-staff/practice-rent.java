// 8.15 Staff level design
// Assignment: From which month on is building cheaper. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-rent.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int wins(double build, double care, double fee, double growth, int months) {
    // your code here
    return -1;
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
        check("wins(120000, 2000, 7000, 0, 60)", "25", () -> wins(120000, 2000, 7000, 0, 60));
        check("wins(162000, 4500, 4000, 50, 60)", "47", () -> wins(162000, 4500, 4000, 50, 60));
        check("wins(162000, 4500, 4000, 0, 60)", "0", () -> wins(162000, 4500, 4000, 0, 60));
        check("wins(1000, 0, 2000, 10, 12)", "1", () -> wins(1000, 0, 2000, 10, 12));
    }
}
