// 7.6 Containers and Kubernetes from zero
// Assignment: One step of a rolling update. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-roll.java (Java 21 or newer).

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
    // your code here
    return new Step(0, 0);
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
