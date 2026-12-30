// 2.6 Rate limiting and load shedding
// Assignment: Write GCRA with a waiting time. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-gcratask.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<Integer> gcra(int[] times, int step, int size) {
    int due = 0;
    int tolerance = (size - 1) * step;
    List<Integer> waits = new ArrayList<>();
    for (int now : times) {
        int start = Math.max(due, now);
        int ahead = start - now;
        if (ahead <= tolerance) {
            due = start + step;
            waits.add(0);
        } else {
            waits.add(ahead - tolerance);
        }
    }
    return waits;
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
        check("gcra(new int[] {0, 0, 0, 0, 0, 1000, 2000}, 2000, 4)", "[0, 0, 0, 0, 2000, 1000, 0]", () -> gcra(new int[] {0, 0, 0, 0, 0, 1000, 2000}, 2000, 4));
        check("gcra(new int[] {0, 100, 200}, 200, 1)", "[0, 100, 0]", () -> gcra(new int[] {0, 100, 200}, 200, 1));
        check("gcra(new int[] {0, 0, 0}, 200, 2)", "[0, 0, 200]", () -> gcra(new int[] {0, 0, 0}, 200, 2));
        check("gcra(new int[] {}, 200, 2)", "[]", () -> gcra(new int[] {}, 200, 2));
        check("gcra(new int[] {5000, 5000, 9000}, 1000, 1)", "[0, 1000, 0]", () -> gcra(new int[] {5000, 5000, 9000}, 1000, 1));
    }
}
