// 2.1 Load balancers, proxies and gateways
// Assignment: Two choices that also see errors. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-twochoice.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int pick(int a, int b, int[] openNow, int[] errors, int penalty) {
    int scoreA = openNow[a] + errors[a] * penalty;
    int scoreB = openNow[b] + errors[b] * penalty;
    return scoreA <= scoreB ? a : b;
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
        check("pick(0, 1, new int[] {3, 5}, new int[] {0, 0}, 10)", "0", () -> pick(0, 1, new int[] {3, 5}, new int[] {0, 0}, 10));
        check("pick(0, 1, new int[] {0, 5}, new int[] {2, 0}, 10)", "1", () -> pick(0, 1, new int[] {0, 5}, new int[] {2, 0}, 10));
        check("pick(1, 0, new int[] {4, 4}, new int[] {0, 0}, 10)", "1", () -> pick(1, 0, new int[] {4, 4}, new int[] {0, 0}, 10));
        check("pick(2, 0, new int[] {1, 9, 0}, new int[] {0, 0, 1}, 0)", "2", () -> pick(2, 0, new int[] {1, 9, 0}, new int[] {0, 0, 1}, 0));
    }
}
