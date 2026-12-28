// 3.6 Partitioning and sharding
// Assignment: A hash ring with weights. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-ringweights.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Point(int place, String machine) {}

static int place(String text) {             // the check number CRC-32, then the remainder by 1000
    int crc = ~0;
    for (char letter : text.toCharArray()) {
        crc ^= letter;
        for (int bit = 0; bit < 8; bit++) crc = (crc & 1) == 1 ? (crc >>> 1) ^ 0xedb88320 : crc >>> 1;
    }
    return (int) ((~crc & 0xffffffffL) % 1000);
}

static List<Point> build(Map<String, Integer> weights) {
    // your code here
    return List.of();
}

static List<String> owners(List<Point> ring, String key, int copies) {
    // your code here
    return List.of();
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
        check("build(Map.of(\"a\", 3, \"b\", 5)).size()", "8", () -> build(Map.of("a", 3, "b", 5)).size());
        check("build(Map.of(\"a\", 2, \"b\", 1)).equals(build(Map.of(\"a\", 2, \"b\", 1)).stream().sorted(Comparator.comparing(Point::place).thenComparing(Point::machine)).toList())", "true", () -> build(Map.of("a", 2, "b", 1)).equals(build(Map.of("a", 2, "b", 1)).stream().sorted(Comparator.comparing(Point::place).thenComparing(Point::machine)).toList()));
        check("owners(List.of(new Point(100, \"a\"), new Point(400, \"b\"), new Point(900, \"c\")), \"x\", 1).equals(List.of(place(\"x\") <= 100 || place(\"x\") > 900 ? \"a\" : place(\"x\") <= 400 ? \"b\" : \"c\"))", "true", () -> owners(List.of(new Point(100, "a"), new Point(400, "b"), new Point(900, "c")), "x", 1).equals(List.of(place("x") <= 100 || place("x") > 900 ? "a" : place("x") <= 400 ? "b" : "c")));
        check("owners(build(Map.of(\"a\", 4, \"b\", 4, \"c\", 4)), \"user\", 3).stream().sorted().toList()", "[a, b, c]", () -> owners(build(Map.of("a", 4, "b", 4, "c", 4)), "user", 3).stream().sorted().toList());
        check("owners(build(Map.of(\"a\", 4, \"b\", 4)), \"user\", 3).stream().sorted().toList()", "[a, b]", () -> owners(build(Map.of("a", 4, "b", 4)), "user", 3).stream().sorted().toList());
        check("owners(List.of(new Point(place(\"k\"), \"here\"), new Point(999, \"last\")), \"k\", 1)", "[here]", () -> owners(List.of(new Point(place("k"), "here"), new Point(999, "last")), "k", 1));
    }
}
