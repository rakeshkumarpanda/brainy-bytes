// 6.7 Resilience: when the neighbours are in trouble
// Assignment: A purse for retries. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-purse.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int retries(String results, int most, double ratio) {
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
        check("retries(\"ssfss\", 10, 0.1)", "1", () -> retries("ssfss", 10, 0.1));
        check("retries(\"ffffffff\", 10, 0.1)", "4", () -> retries("ffffffff", 10, 0.1));
        check("retries(\"sfsfsfsf\", 4, 1)", "4", () -> retries("sfsfsfsf", 4, 1));
        check("retries(\"ffss\".repeat(3), 4, 0.5)", "1", () -> retries("ffss".repeat(3), 4, 0.5));
        check("retries(\"\", 10, 0.1)", "0", () -> retries("", 10, 0.1));
    }
}
