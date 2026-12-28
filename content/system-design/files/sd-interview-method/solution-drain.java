// 1.5 The design interview method
// Assignment: How long until the queue is empty. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-drain.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static Double drain(int burstRate, int burstSeconds, int normalRate, int workerRate) {
    int backlog = Math.max(0, (burstRate - workerRate) * burstSeconds);
    if (backlog == 0) return 0.0;
    int spare = workerRate - normalRate;                 // what is left to empty the queue
    if (spare <= 0) return null;
    return Math.round(10.0 * backlog / spare) / 10.0;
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
        check("drain(20000, 60, 4000, 6000)", "420.0", () -> drain(20000, 60, 4000, 6000));
        check("drain(20000, 60, 4000, 4000)", "null", () -> drain(20000, 60, 4000, 4000));
        check("drain(3000, 60, 1000, 5000)", "0.0", () -> drain(3000, 60, 1000, 5000));
        check("drain(20000, 60, 4000, 10000)", "100.0", () -> drain(20000, 60, 4000, 10000));
    }
}
