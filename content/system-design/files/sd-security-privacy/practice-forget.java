// 7.8 Security and privacy architecture
// Assignment: Plan the deletion of one person. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-forget.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Place(String name, boolean canChange, boolean encrypted) {}

record Action(String name, String what) {
    public String toString() {
        return "(" + name + ", " + what + ")";
    }
}

record Plan(List<Action> actions, int days) {
    public String toString() {
        return "(" + actions + ", " + days + ")";
    }
}

static Plan plan(List<Place> places, int keyBackupDays) {
    // your code here
    return new Plan(List.of(), -1);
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
        check("plan(List.of(new Place(\"database\", true, true), new Place(\"event log\", false, true), new Place(\"search\", true, false), new Place(\"old archive\", false, false)), 7)", "([(database, delete), (event log, shred), (search, delete), (old archive, wait)], 7)", () -> plan(List.of(new Place("database", true, true), new Place("event log", false, true), new Place("search", true, false), new Place("old archive", false, false)), 7));
        check("plan(List.of(new Place(\"database\", true, false)), 7)", "([(database, delete)], 0)", () -> plan(List.of(new Place("database", true, false)), 7));
        check("plan(List.of(), 7)", "([], 0)", () -> plan(List.of(), 7));
        check("plan(List.of(new Place(\"backup\", false, true)), 0)", "([(backup, shred)], 0)", () -> plan(List.of(new Place("backup", false, true)), 0));
    }
}
