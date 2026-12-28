// 5.4 Batch and stream processing
// Assignment: Close windows with a watermark. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-windows.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Event(String source, int minute, int amount) {}

/** The answer is a list of two things: the closed windows, each one as List.of(start, sum), and the dropped sum. */
static List<Object> stream(List<Event> events, int size, int slack) {
    List<List<Integer>> closed = new ArrayList<>();
    int dropped = 0;
    // your code here
    return List.of(closed, dropped);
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
        check("stream(List.of(new Event(\"A\", 1, 5), new Event(\"A\", 6, 1)), 5, 0)", "[[[0, 5]], 0]", () -> stream(List.of(new Event("A", 1, 5), new Event("A", 6, 1)), 5, 0));
        check("stream(List.of(new Event(\"A\", 1, 5), new Event(\"A\", 6, 1), new Event(\"A\", 2, 7)), 5, 0)", "[[[0, 5]], 7]", () -> stream(List.of(new Event("A", 1, 5), new Event("A", 6, 1), new Event("A", 2, 7)), 5, 0));
        check("stream(List.of(new Event(\"A\", 1, 5), new Event(\"A\", 6, 1), new Event(\"A\", 2, 7), new Event(\"A\", 8, 1)), 5, 3)", "[[[0, 12]], 0]", () -> stream(List.of(new Event("A", 1, 5), new Event("A", 6, 1), new Event("A", 2, 7), new Event("A", 8, 1)), 5, 3));
        check("stream(List.of(new Event(\"A\", 1, 1), new Event(\"A\", 20, 1), new Event(\"B\", 3, 1)), 5, 0)", "[[], 0]", () -> stream(List.of(new Event("A", 1, 1), new Event("A", 20, 1), new Event("B", 3, 1)), 5, 0));
        check("stream(List.of(new Event(\"A\", 1, 1), new Event(\"B\", 2, 2), new Event(\"A\", 12, 3), new Event(\"B\", 11, 4), new Event(\"B\", 7, 9)), 5, 0)", "[[[0, 3]], 9]", () -> stream(List.of(new Event("A", 1, 1), new Event("B", 2, 2), new Event("A", 12, 3), new Event("B", 11, 4), new Event("B", 7, 9)), 5, 0));
        check("stream(List.of(), 5, 0)", "[[], 0]", () -> stream(List.of(), 5, 0));
    }
}
