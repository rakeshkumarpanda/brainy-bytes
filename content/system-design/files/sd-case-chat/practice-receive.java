// 8.3 Chat and presence
// Assignment: A phone that notices holes. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-receive.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Result(List<Integer> shown, int have, List<Integer> missing) {
    @Override public String toString() { return "(" + shown + ", " + have + ", " + missing + ")"; }
}

static Result receive(int have, List<Integer> incoming) {
    // your code here
    return new Result(List.of(), -1, List.of());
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
        check("receive(50, List.of(51, 52, 53))", "([51, 52, 53], 53, [])", () -> receive(50, List.of(51, 52, 53)));
        check("receive(50, List.of(52, 51, 52, 54))", "([51, 52], 52, [53])", () -> receive(50, List.of(52, 51, 52, 54)));
        check("receive(50, List.of(49, 50))", "([], 50, [])", () -> receive(50, List.of(49, 50)));
        check("receive(0, List.of(3, 2, 5))", "([], 0, [1, 4])", () -> receive(0, List.of(3, 2, 5)));
        check("receive(0, List.of(3, 2, 1))", "([1, 2, 3], 3, [])", () -> receive(0, List.of(3, 2, 1)));
    }
}
