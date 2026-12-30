// 7.1 Observability: seeing inside a running system
// Assignment: The critical path of a trace. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-critical.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// The first span has no parent, so its parent is null.
record Span(String id, String parent, int start, int end) {}

static Span span(String id, String parent, int start, int end) {
    return new Span(id, parent, start, end);
}

static Map<String, Integer> selfTimes(List<Span> spans) {
    var own = new LinkedHashMap<String, Integer>();
    for (Span s : spans) own.put(s.id(), s.end() - s.start());
    for (Span s : spans) {
        if (s.parent() != null) own.merge(s.parent(), s.start() - s.end(), Integer::sum);
    }
    return own;
}

// writes the times as text for the tests
static String show(Map<String, Integer> own) {
    return own.toString().replace("=", ": ");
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
        check("show(selfTimes(List.of(span(\"a\", null, 0, 100))))", "{a: 100}", () -> show(selfTimes(List.of(span("a", null, 0, 100)))));
        check("show(selfTimes(List.of(span(\"a\", null, 0, 100), span(\"b\", \"a\", 20, 80))))", "{a: 40, b: 60}", () -> show(selfTimes(List.of(span("a", null, 0, 100), span("b", "a", 20, 80)))));
        check("show(selfTimes(List.of(span(\"g\", null, 0, 260), span(\"o\", \"g\", 20, 250), span(\"s\", \"o\", 50, 90), span(\"p\", \"o\", 90, 250))))", "{g: 30, o: 30, s: 40, p: 160}", () -> show(selfTimes(List.of(span("g", null, 0, 260), span("o", "g", 20, 250), span("s", "o", 50, 90), span("p", "o", 90, 250)))));
        check("show(selfTimes(List.of()))", "{}", () -> show(selfTimes(List.of())));
    }
}
