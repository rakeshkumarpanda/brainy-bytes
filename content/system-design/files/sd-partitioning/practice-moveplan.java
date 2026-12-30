// 3.6 Partitioning and sharding
// Assignment: Move as few boxes as possible. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-moveplan.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// One line of the table. The table is a list, because its order counts.
record Machine(String name, List<Integer> boxes) {}

record Move(int box, String from, String to) {
    public String toString() {
        return "(" + box + ", " + from + ", " + to + ")";
    }
}

static List<Move> plan(List<Machine> table, List<String> machines) {
    // your code here
    return List.of();
}

// The table of the last test: eight machines with 15 boxes each.
static List<Machine> eight() {
    List<Machine> table = new ArrayList<>();
    for (int i = 0; i < 8; i++) table.add(new Machine("abcdefgh".substring(i, i + 1), IntStream.range(i * 15, i * 15 + 15).boxed().toList()));
    return table;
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
        check("plan(List.of(new Machine(\"a\", List.of(0, 1, 2)), new Machine(\"b\", List.of(3, 4, 5))), List.of(\"a\", \"b\", \"c\"))", "[(2, a, c), (5, b, c)]", () -> plan(List.of(new Machine("a", List.of(0, 1, 2)), new Machine("b", List.of(3, 4, 5))), List.of("a", "b", "c")));
        check("plan(List.of(new Machine(\"a\", List.of(0, 1)), new Machine(\"b\", List.of(2, 3))), List.of(\"a\", \"b\"))", "[]", () -> plan(List.of(new Machine("a", List.of(0, 1)), new Machine("b", List.of(2, 3))), List.of("a", "b")));
        check("plan(List.of(new Machine(\"a\", List.of(0, 1)), new Machine(\"b\", List.of(2, 3)), new Machine(\"c\", List.of(4, 5))), List.of(\"a\", \"b\"))", "[(5, c, a), (4, c, b)]", () -> plan(List.of(new Machine("a", List.of(0, 1)), new Machine("b", List.of(2, 3)), new Machine("c", List.of(4, 5))), List.of("a", "b")));
        check("plan(List.of(new Machine(\"a\", List.of(0, 1, 2, 3, 4)), new Machine(\"b\", List.of())), List.of(\"a\", \"b\"))", "[(4, a, b), (3, a, b)]", () -> plan(List.of(new Machine("a", List.of(0, 1, 2, 3, 4)), new Machine("b", List.of())), List.of("a", "b")));
        check("plan(eight(), List.of(\"abcdefghijkl\".split(\"\"))).size()", "40", () -> plan(eight(), List.of("abcdefghijkl".split(""))).size());
    }
}
