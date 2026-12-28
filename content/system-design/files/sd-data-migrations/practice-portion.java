// 7.4 Changing data while the system runs
// Assignment: One portion of a backfill. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-portion.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static class Row {
    final int id;
    final String name;
    String full;                       // null if the new column is empty

    Row(int id, String name, String full) {
        this.id = id;
        this.name = name;
        this.full = full;
    }
}

// last is null if there are no more rows
record Portion(int filled, Integer last) {
    @Override public String toString() { return "(" + filled + ", " + last + ")"; }
}

// the last test runs a portion and then looks at the first row
static List<Object> withFirst(List<Row> rows, int last, int size) {
    return List.of(portion(rows, last, size), rows.get(0).full);
}

static Portion portion(List<Row> rows, int last, int size) {
    // your code here
    return new Portion(-1, null);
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
        check("portion(List.of(new Row(1, \"a\", null), new Row(4, \"b\", null), new Row(9, \"c\", null)), 0, 2)", "(2, 4)", () -> portion(List.of(new Row(1, "a", null), new Row(4, "b", null), new Row(9, "c", null)), 0, 2));
        check("portion(List.of(new Row(1, \"a\", \"A new\"), new Row(4, \"b\", null)), 0, 2)", "(1, 4)", () -> portion(List.of(new Row(1, "a", "A new"), new Row(4, "b", null)), 0, 2));
        check("portion(List.of(new Row(1, \"a\", \"x\"), new Row(4, \"b\", \"y\"), new Row(9, \"c\", null)), 0, 2)", "(0, 4)", () -> portion(List.of(new Row(1, "a", "x"), new Row(4, "b", "y"), new Row(9, "c", null)), 0, 2));
        check("portion(List.of(new Row(1, \"a\", null)), 1, 2)", "(0, null)", () -> portion(List.of(new Row(1, "a", null)), 1, 2));
        check("withFirst(List.of(new Row(3, \"old\", \"Asha\")), 0, 5)", "[(0, 3), Asha]", () -> withFirst(List.of(new Row(3, "old", "Asha")), 0, 5));
    }
}
