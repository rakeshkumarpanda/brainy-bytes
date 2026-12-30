// 8.3 Chat and presence
// Assignment: The ticks of a group. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-ticks.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Mark(int delivered, int read) {
    @Override public String toString() { return "(" + delivered + ", " + read + ")"; }
}

static String ticks(int n, List<Mark> marks) {
    if (marks.stream().allMatch(m -> m.read() >= n)) return "read";
    if (marks.stream().allMatch(m -> m.delivered() >= n)) return "delivered";
    return "sent";
}

static Mark merge(Mark old, Mark fresh) {
    return new Mark(Math.max(old.delivered(), fresh.delivered()), Math.max(old.read(), fresh.read()));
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
        check("ticks(5, List.of(new Mark(7, 6), new Mark(5, 5)))", "read", () -> ticks(5, List.of(new Mark(7, 6), new Mark(5, 5))));
        check("ticks(5, List.of(new Mark(7, 6), new Mark(5, 4)))", "delivered", () -> ticks(5, List.of(new Mark(7, 6), new Mark(5, 4))));
        check("ticks(5, List.of(new Mark(7, 6), new Mark(4, 4)))", "sent", () -> ticks(5, List.of(new Mark(7, 6), new Mark(4, 4))));
        check("merge(new Mark(5, 3), new Mark(4, 4))", "(5, 4)", () -> merge(new Mark(5, 3), new Mark(4, 4)));
        check("merge(merge(new Mark(0, 0), new Mark(9, 9)), new Mark(2, 1))", "(9, 9)", () -> merge(merge(new Mark(0, 0), new Mark(9, 9)), new Mark(2, 1)));
    }
}
