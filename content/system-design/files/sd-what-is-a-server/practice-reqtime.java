// 1.1 What happens when you open a link
// Assignment: Add up the time of one request. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-reqtime.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int requestTime(int rtt, boolean dnsCached, boolean reuse, boolean cacheHit) {
    // your code here. Whole milliseconds are enough, every rtt in the tests is an even number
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
        check("requestTime(40, false, false, false)", "197", () -> requestTime(40, false, false, false));
        check("requestTime(40, true, true, true)", "47", () -> requestTime(40, true, true, true));
        check("requestTime(100, true, false, true)", "307", () -> requestTime(100, true, false, true));
        check("requestTime(10, false, true, false)", "57", () -> requestTime(10, false, true, false));
    }
}
