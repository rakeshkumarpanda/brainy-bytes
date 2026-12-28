// 7.7 Compute, autoscaling and cost
// Assignment: How many workers does the queue need. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-workers.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int workers(int waiting, double jobSeconds, double maxWait, int now, int lowest, int highest) {
    int wanted = (int) Math.ceil(waiting * jobSeconds / maxWait);
    if (wanted < now) wanted = now - 1;
    return Math.max(lowest, Math.min(highest, wanted));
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
        check("workers(1500, 0.1, 10, 10, 2, 50)", "15", () -> workers(1500, 0.1, 10, 10, 2, 50));
        check("workers(0, 0.1, 10, 10, 2, 50)", "9", () -> workers(0, 0.1, 10, 10, 2, 50));
        check("workers(90000, 0.1, 10, 10, 2, 50)", "50", () -> workers(90000, 0.1, 10, 10, 2, 50));
        check("workers(0, 0.1, 10, 2, 2, 50)", "2", () -> workers(0, 0.1, 10, 2, 2, 50));
        check("workers(101, 1, 10, 3, 2, 50)", "11", () -> workers(101, 1, 10, 3, 2, 50));
    }
}
