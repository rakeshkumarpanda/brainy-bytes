// 8.9 Design a web crawler and a job scheduler
// Assignment: Which result counts. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-ledger.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Event(int second, String what, String worker) {}

// who finished, null if nobody did, and the number of loans
record Result(String done, int loans) {
    public String toString() { return "(" + done + ", " + loans + ")"; }
}

static Result ledger(List<Event> events, int lease) {
    String holder = null;
    int until = 0, number = 0;
    for (Event event : events) {
        if (event.what().equals("take") && (holder == null || event.second() >= until)) {
            holder = event.worker();
            until = event.second() + lease;
            number++;
        } else if (event.what().equals("finish") && event.worker().equals(holder)) {
            return new Result(holder, number);           // nothing changes after this
        }
    }
    return new Result(null, number);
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
        check("ledger(List.of(new Event(0, \"take\", \"A\"), new Event(70, \"take\", \"B\"), new Event(90, \"finish\", \"B\"), new Event(95, \"finish\", \"A\")), 60)", "(B, 2)", () -> ledger(List.of(new Event(0, "take", "A"), new Event(70, "take", "B"), new Event(90, "finish", "B"), new Event(95, "finish", "A")), 60));
        check("ledger(List.of(new Event(0, \"take\", \"A\"), new Event(30, \"take\", \"B\"), new Event(50, \"finish\", \"A\")), 60)", "(A, 1)", () -> ledger(List.of(new Event(0, "take", "A"), new Event(30, "take", "B"), new Event(50, "finish", "A")), 60));
        check("ledger(List.of(new Event(0, \"take\", \"A\"), new Event(60, \"take\", \"B\"), new Event(61, \"finish\", \"A\")), 60)", "(null, 2)", () -> ledger(List.of(new Event(0, "take", "A"), new Event(60, "take", "B"), new Event(61, "finish", "A")), 60));
        check("ledger(List.of(new Event(0, \"take\", \"A\"), new Event(80, \"finish\", \"A\")), 60)", "(A, 1)", () -> ledger(List.of(new Event(0, "take", "A"), new Event(80, "finish", "A")), 60));
    }
}
