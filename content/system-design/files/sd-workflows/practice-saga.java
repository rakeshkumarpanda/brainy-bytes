// 5.3 Sagas, durable execution, event sourcing and CQRS
// Assignment: A saga that reports every call. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-saga.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
/** tries is null when the step has no undo. */
record Step(String name, boolean ok, Integer tries) {}

static List<String> saga(List<Step> steps) {
    // your code here
    return List.of();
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
        check("saga(List.of(new Step(\"flight\", true, 1), new Step(\"hotel\", true, 1)))", "[do flight, do hotel]", () -> saga(List.of(new Step("flight", true, 1), new Step("hotel", true, 1))));
        check("saga(List.of(new Step(\"flight\", true, 1), new Step(\"hotel\", true, 2), new Step(\"car\", false, 1)))", "[do flight, do hotel, do car, undo hotel, undo hotel, undo flight]", () -> saga(List.of(new Step("flight", true, 1), new Step("hotel", true, 2), new Step("car", false, 1))));
        check("saga(List.of(new Step(\"mail\", true, null), new Step(\"car\", false, 1)))", "[do mail, do car, person mail]", () -> saga(List.of(new Step("mail", true, null), new Step("car", false, 1))));
        check("saga(List.of(new Step(\"flight\", false, 3), new Step(\"hotel\", true, 1)))", "[do flight]", () -> saga(List.of(new Step("flight", false, 3), new Step("hotel", true, 1))));
        check("saga(List.of())", "[]", () -> saga(List.of()));
        check("saga(List.of(new Step(\"a\", true, 1), new Step(\"b\", true, null), new Step(\"c\", true, 1), new Step(\"d\", false, null)))", "[do a, do b, do c, do d, undo c, person b, undo a]", () -> saga(List.of(new Step("a", true, 1), new Step("b", true, null), new Step("c", true, 1), new Step("d", false, null))));
    }
}
