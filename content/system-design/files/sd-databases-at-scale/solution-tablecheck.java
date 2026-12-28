// 3.7 Databases at scale
// Assignment: Which tables are in danger. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-tablecheck.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Table(String name, long rows, long dead, long age, double scale) {
    Table(String name, long rows, long dead, long age) {       // without a scale it is 0.2
        this(name, rows, dead, age, 0.2);
    }
}

static List<String> inDanger(List<Table> tables, int oldestTxMinutes) {
    List<String> out = new ArrayList<>();
    boolean dirty = false;
    for (Table t : tables) {
        boolean due = t.dead() > 50 + t.scale() * t.rows();
        boolean bloated = t.dead() > t.rows();
        dirty = dirty || due || bloated;
        if (due) out.add(t.name() + ": vacuum due");
        if (bloated) out.add(t.name() + ": bloated");
        if (t.age() > 500_000_000) out.add(t.name() + ": freeze now");
    }
    if (dirty && oldestTxMinutes > 30) out.add("close the old transaction first");
    return out;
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
        check("inDanger(List.of(new Table(\"a\", 1000, 250, 5)), 0)", "[]", () -> inDanger(List.of(new Table("a", 1000, 250, 5)), 0));
        check("inDanger(List.of(new Table(\"a\", 1000, 251, 5)), 0)", "[a: vacuum due]", () -> inDanger(List.of(new Table("a", 1000, 251, 5)), 0));
        check("inDanger(List.of(new Table(\"a\", 10, 40, 5)), 90)", "[a: bloated, close the old transaction first]", () -> inDanger(List.of(new Table("a", 10, 40, 5)), 90));
        check("inDanger(List.of(new Table(\"big\", 1_000_000, 20_000, 600_000_000, 0.01)), 5)", "[big: vacuum due, big: freeze now]", () -> inDanger(List.of(new Table("big", 1_000_000, 20_000, 600_000_000, 0.01)), 5));
        check("inDanger(List.of(new Table(\"x\", 100, 0, 500_000_001)), 90)", "[x: freeze now]", () -> inDanger(List.of(new Table("x", 100, 0, 500_000_001)), 90));
    }
}
