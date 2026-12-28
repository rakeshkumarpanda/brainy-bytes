// 8.6 Design ticket booking and flash sales
// Assignment: Holds that end by themselves. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-seats.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Event(int minute, String kind, String who) {}

static List<Boolean> seats(int length, Event... events) {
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
        check("seats(10, new Event(0, \"hold\", \"A\"), new Event(5, \"hold\", \"B\"), new Event(8, \"pay\", \"A\"), new Event(20, \"hold\", \"B\"))", "[true, false, true, false]", () -> seats(10, new Event(0, "hold", "A"), new Event(5, "hold", "B"), new Event(8, "pay", "A"), new Event(20, "hold", "B")));
        check("seats(10, new Event(0, \"hold\", \"A\"), new Event(10, \"hold\", \"B\"), new Event(12, \"pay\", \"A\"), new Event(13, \"pay\", \"B\"))", "[true, true, false, true]", () -> seats(10, new Event(0, "hold", "A"), new Event(10, "hold", "B"), new Event(12, "pay", "A"), new Event(13, "pay", "B")));
        check("seats(10, new Event(0, \"hold\", \"A\"), new Event(12, \"pay\", \"A\"))", "[true, false]", () -> seats(10, new Event(0, "hold", "A"), new Event(12, "pay", "A")));
        check("seats(10)", "[]", () -> seats(10));
    }
}
