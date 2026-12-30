// 4.5 Isolation anomalies and distributed transactions
// Assignment: After the crash. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-recover.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static String decide(List<String> states, String log) {
    boolean yes = "commit".equals(log) || states.contains("committed");       // written this way round, log may be null
    boolean no = "abort".equals(log) || "".equals(log) || states.contains("aborted") || states.contains("working");
    if (yes && no) return "broken";
    return yes ? "commit" : no ? "abort" : "wait";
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
        check("decide(List.of(\"yes\", \"yes\"), \"commit\")", "commit", () -> decide(List.of("yes", "yes"), "commit"));
        check("decide(List.of(\"yes\", \"yes\"), \"\")", "abort", () -> decide(List.of("yes", "yes"), ""));
        check("decide(List.of(\"yes\", \"yes\"), null)", "wait", () -> decide(List.of("yes", "yes"), null));
        check("decide(List.of(\"yes\", \"committed\"), null)", "commit", () -> decide(List.of("yes", "committed"), null));
        check("decide(List.of(\"yes\", \"working\"), null)", "abort", () -> decide(List.of("yes", "working"), null));
        check("decide(List.of(\"yes\", \"aborted\"), null)", "abort", () -> decide(List.of("yes", "aborted"), null));
        check("decide(List.of(\"committed\", \"aborted\"), null)", "broken", () -> decide(List.of("committed", "aborted"), null));
        check("decide(List.of(\"committed\", \"yes\"), \"\")", "broken", () -> decide(List.of("committed", "yes"), ""));
        check("decide(List.of(\"working\", \"yes\"), \"commit\")", "broken", () -> decide(List.of("working", "yes"), "commit"));
    }
}
