// 5.1 Logs, Kafka and brokers
// Assignment: What a crash repeats. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-repeat.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<Integer> handled(int total, int every, int... crashes) {
    int[] times = new int[total];
    int saved = 0;
    for (int run = 0; run <= crashes.length; run++) {
        int crash = run < crashes.length ? crashes[run] : -1;      // -1: the last run never crashes
        int place = saved;
        for (int done = 1; place < total; done++) {
            times[place]++;
            place++;
            if (done == crash) break;                              // the work is done, and the place is not saved yet
            if (done % every == 0) saved = place;
            if (place == total) return Arrays.stream(times).boxed().toList();
        }
    }
    return Arrays.stream(times).boxed().toList();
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
        check("handled(5, 2)", "[1, 1, 1, 1, 1]", () -> handled(5, 2));
        check("handled(5, 2, 3)", "[1, 1, 2, 1, 1]", () -> handled(5, 2, 3));
        check("handled(6, 3, 2, 2)", "[3, 3, 1, 1, 1, 1]", () -> handled(6, 3, 2, 2));
        check("handled(6, 1, 2)", "[1, 2, 1, 1, 1, 1]", () -> handled(6, 1, 2));
        check("handled(4, 10, 4, 4)", "[3, 3, 3, 3]", () -> handled(4, 10, 4, 4));
        check("handled(3, 2, 9)", "[1, 1, 1]", () -> handled(3, 2, 9));
    }
}
