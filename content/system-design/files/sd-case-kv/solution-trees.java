// 8.11 Design a distributed key value store
// Assignment: Compare two copies through a tree. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-trees.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Result(List<Integer> boxes, int compared) {
    public String toString() { return "(" + boxes + ", " + compared + ")"; }
}

static List<List<String>> tree(List<String> level) {
    List<List<String>> levels = new ArrayList<>();
    levels.add(level);
    while (level.size() > 1) {
        List<String> above = new ArrayList<>();
        for (int i = 0; i < level.size(); i += 2) above.add("(" + level.get(i) + level.get(i + 1) + ")");
        level = above;
        levels.add(0, level);
    }
    return levels;
}

static Result compare(List<String> a, List<String> b) {
    List<List<String>> left = tree(a), right = tree(b);
    List<Integer> look = List.of(0), bad = List.of();
    int compared = 0;
    for (int depth = 0; depth < left.size(); depth++) {
        compared += look.size();
        bad = new ArrayList<>();
        for (int i : look) {
            if (!left.get(depth).get(i).equals(right.get(depth).get(i))) bad.add(i);
        }
        look = new ArrayList<>();
        for (int i : bad) {
            look.add(2 * i);
            look.add(2 * i + 1);
        }
    }
    return new Result(bad, compared);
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
        check("compare(List.of(\"abcdefgh\".split(\"\")), List.of(\"abcdXfgh\".split(\"\")))", "([4], 7)", () -> compare(List.of("abcdefgh".split("")), List.of("abcdXfgh".split(""))));
        check("compare(List.of(\"abcdefgh\".split(\"\")), List.of(\"abcdefgh\".split(\"\")))", "([], 1)", () -> compare(List.of("abcdefgh".split("")), List.of("abcdefgh".split(""))));
        check("compare(List.of(\"abcd\".split(\"\")), List.of(\"Xbcd\".split(\"\")))", "([0], 5)", () -> compare(List.of("abcd".split("")), List.of("Xbcd".split(""))));
        check("compare(List.of(\"abcd\".split(\"\")), List.of(\"XbcY\".split(\"\")))", "([0, 3], 7)", () -> compare(List.of("abcd".split("")), List.of("XbcY".split(""))));
        check("compare(List.of(\"a\"), List.of(\"b\"))", "([0], 1)", () -> compare(List.of("a"), List.of("b")));
    }
}
