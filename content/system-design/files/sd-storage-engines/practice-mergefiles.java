// 3.3 Logs, LSM trees and B-trees
// Assignment: Merge sorted files. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-mergefiles.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// value is null for a tombstone
record Entry(int key, String value) {
    public String toString() {
        return "(" + key + ", " + value + ")";
    }
}

static List<Entry> mergeFiles(List<List<Entry>> files, boolean last) {
    // your code here
    return List.of(new Entry(0, "?"));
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
        check("mergeFiles(List.of(List.of(new Entry(1, \"new\"), new Entry(3, \"c\")), List.of(new Entry(1, \"old\"), new Entry(2, \"b\"))), true)", "[(1, new), (2, b), (3, c)]", () -> mergeFiles(List.of(List.of(new Entry(1, "new"), new Entry(3, "c")), List.of(new Entry(1, "old"), new Entry(2, "b"))), true));
        check("mergeFiles(List.of(List.of(new Entry(2, null)), List.of(new Entry(1, \"a\"), new Entry(2, \"b\"))), true)", "[(1, a)]", () -> mergeFiles(List.of(List.of(new Entry(2, null)), List.of(new Entry(1, "a"), new Entry(2, "b"))), true));
        check("mergeFiles(List.of(List.of(new Entry(2, null)), List.of(new Entry(1, \"a\"), new Entry(2, \"b\"))), false)", "[(1, a), (2, null)]", () -> mergeFiles(List.of(List.of(new Entry(2, null)), List.of(new Entry(1, "a"), new Entry(2, "b"))), false));
        check("mergeFiles(List.of(List.of(new Entry(5, \"z\")), List.of(new Entry(5, null)), List.of(new Entry(5, \"y\"))), true)", "[(5, z)]", () -> mergeFiles(List.of(List.of(new Entry(5, "z")), List.of(new Entry(5, null)), List.of(new Entry(5, "y"))), true));
        check("mergeFiles(List.of(), true)", "[]", () -> mergeFiles(List.of(), true));
    }
}
