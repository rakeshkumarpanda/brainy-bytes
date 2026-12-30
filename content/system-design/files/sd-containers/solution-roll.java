// 7.6 Containers and Kubernetes from zero
// Assignment: One step of a rolling update. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-roll.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Step(int stop, int start) {
    public String toString() {
        return "(" + stop + ", " + start + ")";
    }
}

static Step nextStep(int wanted, int surge, int missing, int old, int newReady, int newStarting) {
    int stop = Math.max(0, Math.min(old, old + newReady - (wanted - missing)));
    int left = old - stop;
    int fresh = newReady + newStarting;
    int start = Math.min(wanted - fresh, wanted + surge - left - fresh);
    return new Step(stop, Math.max(0, start));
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
        check("nextStep(4, 1, 0, 4, 0, 0)", "(0, 1)", () -> nextStep(4, 1, 0, 4, 0, 0));
        check("nextStep(4, 1, 0, 4, 0, 1)", "(0, 0)", () -> nextStep(4, 1, 0, 4, 0, 1));
        check("nextStep(4, 1, 0, 4, 1, 0)", "(1, 1)", () -> nextStep(4, 1, 0, 4, 1, 0));
        check("nextStep(4, 0, 1, 4, 0, 0)", "(1, 1)", () -> nextStep(4, 0, 1, 4, 0, 0));
        check("nextStep(4, 1, 0, 1, 4, 0)", "(1, 0)", () -> nextStep(4, 1, 0, 1, 4, 0));
    }
}
