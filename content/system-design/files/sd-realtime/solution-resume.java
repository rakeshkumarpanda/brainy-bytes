// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Assignment: What does the returning client get?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-resume.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Event(int number, String text) {}

// The result is a list of texts, or the single text "load". Both are objects, so the return type is Object.
static Object resume(List<Event> memory, int newest, int last) {
    if (last > newest) return "load";
    List<String> missed = memory.stream().filter(e -> e.number() > last).map(Event::text).toList();
    if (missed.size() != newest - last) return "load";          // there must be exactly this many
    return missed;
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
        check("resume(List.of(new Event(4, \"d\"), new Event(5, \"e\")), 5, 3)", "[d, e]", () -> resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 3));
        check("resume(List.of(new Event(4, \"d\"), new Event(5, \"e\")), 5, 5)", "[]", () -> resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 5));
        check("resume(List.of(new Event(4, \"d\"), new Event(5, \"e\")), 5, 2)", "load", () -> resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 2));
        check("resume(List.of(new Event(4, \"d\"), new Event(5, \"e\")), 5, 9)", "load", () -> resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 9));
        check("resume(List.of(), 5, 5)", "[]", () -> resume(List.of(), 5, 5));
        check("resume(List.of(), 5, 4)", "load", () -> resume(List.of(), 5, 4));
        check("resume(List.of(new Event(4, \"d\"), new Event(5, \"e\")), 5, 4)", "[e]", () -> resume(List.of(new Event(4, "d"), new Event(5, "e")), 5, 4));
    }
}
