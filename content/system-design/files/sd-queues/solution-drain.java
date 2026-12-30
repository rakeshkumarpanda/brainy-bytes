// 2.5 Queues and async work
// Assignment: When is the backlog gone. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-drain.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<Integer> drain(int[] arrivals, int capacity) {
    int waiting = 0, largest = 0, minutes = 0;
    for (int arrive : arrivals) {
        waiting = Math.max(0, waiting + arrive - capacity);
        largest = Math.max(largest, waiting);
        if (waiting > 0) minutes++;
    }
    return List.of(largest, minutes);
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
        check("drain(new int[] {40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40}, 100)", "[300, 7]", () -> drain(new int[] {40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40}, 100));
        check("drain(new int[] {10, 10}, 10)", "[0, 0]", () -> drain(new int[] {10, 10}, 10));
        check("drain(new int[] {5, 5, 5}, 4)", "[3, 3]", () -> drain(new int[] {5, 5, 5}, 4));
        check("drain(new int[] {}, 5)", "[0, 0]", () -> drain(new int[] {}, 5));
        check("drain(new int[] {2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1}, 4)", "[15, 7]", () -> drain(new int[] {2, 2, 9, 9, 9, 1, 1, 1, 1, 1, 1, 1}, 4));
    }
}
