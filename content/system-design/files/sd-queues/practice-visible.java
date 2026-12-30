// 2.5 Queues and async work
// Assignment: Play a queue with a visibility timeout. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-visible.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static final int NEVER = Integer.MAX_VALUE;      // stands in crashes for a worker that never crashes

static int deliveries(int job, int timeout, int[] crashes) {
    // your code here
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
        check("deliveries(4, 6, new int[] {})", "1", () -> deliveries(4, 6, new int[] {}));
        check("deliveries(4, 6, new int[] {2})", "2", () -> deliveries(4, 6, new int[] {2}));
        check("deliveries(9, 6, new int[] {})", "2", () -> deliveries(9, 6, new int[] {}));
        check("deliveries(6, 6, new int[] {NEVER})", "1", () -> deliveries(6, 6, new int[] {NEVER}));
        check("deliveries(4, 6, new int[] {1, 3, 0})", "4", () -> deliveries(4, 6, new int[] {1, 3, 0}));
        check("deliveries(13, 6, new int[] {})", "3", () -> deliveries(13, 6, new int[] {}));
    }
}
