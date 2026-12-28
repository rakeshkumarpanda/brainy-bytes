// 8.5 Design nearby search and ride hailing
// Assignment: A trip that refuses nonsense. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-trip.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Result(String state, int refused) {
    @Override public String toString() { return "(" + state + ", " + refused + ")"; }
}

static Result trip(List<String> messages) {
    String state = "asked";
    int refused = 0;
    // your code here
    return new Result(state, refused);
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
        check("trip(List.of(\"offer\", \"accept\", \"arrive\", \"start\", \"finish\"))", "(finished, 0)", () -> trip(List.of("offer", "accept", "arrive", "start", "finish")));
        check("trip(List.of(\"offer\", \"cancel\", \"accept\"))", "(cancelled, 1)", () -> trip(List.of("offer", "cancel", "accept")));
        check("trip(List.of(\"offer\", \"timeout\", \"accept\", \"offer\", \"accept\", \"accept\"))", "(accepted, 2)", () -> trip(List.of("offer", "timeout", "accept", "offer", "accept", "accept")));
        check("trip(List.of(\"offer\", \"accept\", \"arrive\", \"start\", \"cancel\"))", "(driving, 1)", () -> trip(List.of("offer", "accept", "arrive", "start", "cancel")));
    }
}
