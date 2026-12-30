// 3.7 Databases at scale
// Assignment: A table that charges for reading. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-readunits.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// The result of a query. The tests print it with toString.
record Answer(List<String> keys, double units) {
    public String toString() {
        return "(" + keys + ", " + units + ")";
    }
}

static class Table {
    void put(String pk, String sk, int size) {
        // your code here
    }

    // Java has no optional arguments: a limit of 0 means no limit, and where can be null.
    Answer query(String pk, String prefix, boolean newest, int limit, boolean strong, Predicate<String> where) {
        // your code here
        return new Answer(List.of(), 0);
    }
}

static Table demo() {
    Table t = new Table();
    for (int n = 1; n < 10; n++) t.put("c1", "ORDER#" + n, 1000);
    t.put("c1", "PROFILE", 200);
    t.put("c2", "ORDER#1", 9000);
    return t;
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
        check("demo().query(\"c1\", \"PROFILE\", false, 0, true, null)", "([PROFILE], 1.0)", () -> demo().query("c1", "PROFILE", false, 0, true, null));
        check("demo().query(\"c1\", \"ORDER#\", true, 3, false, null)", "([ORDER#9, ORDER#8, ORDER#7], 0.5)", () -> demo().query("c1", "ORDER#", true, 3, false, null));
        check("demo().query(\"c1\", \"ORDER#\", false, 0, true, null).units()", "3.0", () -> demo().query("c1", "ORDER#", false, 0, true, null).units());
        check("demo().query(\"c1\", \"ORDER#\", false, 0, true, sk -> sk.endsWith(\"4\"))", "([ORDER#4], 3.0)", () -> demo().query("c1", "ORDER#", false, 0, true, sk -> sk.endsWith("4")));
        check("demo().query(\"c2\", \"\", false, 0, false, null)", "([ORDER#1], 1.5)", () -> demo().query("c2", "", false, 0, false, null));
        check("demo().query(\"nobody\", \"\", false, 0, true, null)", "([], 1.0)", () -> demo().query("nobody", "", false, 0, true, null));
    }
}
