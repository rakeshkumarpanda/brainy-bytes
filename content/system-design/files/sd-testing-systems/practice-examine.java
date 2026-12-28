// 6.9 Testing distributed systems
// Assignment: The examiner. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-examine.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// answer is "ok", "refused" or "unknown".
record Operation(int key, String answer) {}

static Operation op(int key, String answer) {
    return new Operation(key, answer);
}

static Map<String, List<Integer>> examine(List<Operation> history, List<Integer> end) {
    // your code here. The word final has a meaning in Java, so the list is called end.
    return new LinkedHashMap<>();
}

// writes the verdict as text for the tests
static String show(Map<String, List<Integer>> verdict) {
    return verdict.toString().replace("=", ": ");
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
        check("show(examine(List.of(op(1, \"ok\"), op(2, \"unknown\"), op(3, \"ok\")), List.of(1, 3)))", "{lost: [], invented: [], double: []}", () -> show(examine(List.of(op(1, "ok"), op(2, "unknown"), op(3, "ok")), List.of(1, 3))));
        check("show(examine(List.of(op(1, \"ok\"), op(2, \"unknown\"), op(3, \"ok\")), List.of(1, 2)))", "{lost: [3], invented: [], double: []}", () -> show(examine(List.of(op(1, "ok"), op(2, "unknown"), op(3, "ok")), List.of(1, 2))));
        check("show(examine(List.of(op(1, \"refused\"), op(2, \"ok\")), List.of(1, 2, 2, 9)))", "{lost: [], invented: [1, 9], double: [2]}", () -> show(examine(List.of(op(1, "refused"), op(2, "ok")), List.of(1, 2, 2, 9))));
        check("show(examine(List.of(), List.of()))", "{lost: [], invented: [], double: []}", () -> show(examine(List.of(), List.of())));
    }
}
