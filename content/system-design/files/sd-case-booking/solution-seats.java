// 8.6 Design ticket booking and flash sales
// Assignment: Holds that end by themselves. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-seats.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Event(int minute, String kind, String who) {}

static List<Boolean> seats(int length, Event... events) {
    String state = "free", holder = "";
    int until = 0;
    List<Boolean> answers = new ArrayList<>();
    for (Event e : events) {
        boolean ok = false;
        if (e.kind().equals("hold") && (state.equals("free") || (state.equals("held") && e.minute() >= until))) {
            state = "held";
            holder = e.who();
            until = e.minute() + length;
            ok = true;
        } else if (e.kind().equals("pay") && state.equals("held") && holder.equals(e.who()) && e.minute() < until) {
            state = "sold";
            ok = true;
        }
        answers.add(ok);
    }
    return answers;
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
