// 6.6 Anatomy of a production service
// Assignment: What to answer to the doctor. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-probes.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record State(boolean started, boolean stuck, boolean database, boolean leaving) {}

static int probe(String kind, State state) {
    boolean ok = kind.equals("live") ? !state.stuck() : state.started() && !state.stuck() && !state.leaving();
    return ok ? 200 : 503;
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
        check("probe(\"live\", new State(true, false, false, false))", "200", () -> probe("live", new State(true, false, false, false)));
        check("probe(\"live\", new State(true, true, true, false))", "503", () -> probe("live", new State(true, true, true, false)));
        check("probe(\"ready\", new State(false, false, true, false))", "503", () -> probe("ready", new State(false, false, true, false)));
        check("probe(\"ready\", new State(true, false, false, false))", "200", () -> probe("ready", new State(true, false, false, false)));
        check("probe(\"ready\", new State(true, false, true, true))", "503", () -> probe("ready", new State(true, false, true, true)));
    }
}
