// 4.4 Consensus, leases and coordination
// Assignment: A storage with a fence for each file. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-fences.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static class Storage {
    private final Map<String, String> text = new HashMap<>();
    private final Map<String, Integer> highest = new HashMap<>();

    private boolean seen(String file, int token) {
        if (token < highest.getOrDefault(file, 0)) return false;
        highest.put(file, token);
        return true;
    }

    String write(String file, int token, String newText) {
        if (!seen(file, token)) return "too old";
        text.put(file, newText);
        return "ok";
    }

    String read(String file, int token) {
        return seen(file, token) ? text.get(file) : "too old";
    }
}

/** One call. A read has no text. */
record Call(String name, String file, int token, String text) {}

static Call write(String file, int token, String text) {
    return new Call("write", file, token, text);
}

static Call read(String file, int token) {
    return new Call("read", file, token, null);
}

static List<String> play(Call... calls) {
    Storage s = new Storage();
    List<String> answers = new ArrayList<>();
    for (Call c : calls) {
        answers.add(c.name().equals("write") ? s.write(c.file(), c.token(), c.text()) : s.read(c.file(), c.token()));
    }
    return answers;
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
        check("play(write(\"a\", 33, \"x\"), write(\"a\", 34, \"y\"), write(\"a\", 33, \"z\"), read(\"a\", 34))", "[ok, ok, too old, y]", () -> play(write("a", 33, "x"), write("a", 34, "y"), write("a", 33, "z"), read("a", 34)));
        check("play(write(\"a\", 33, \"x\"), read(\"a\", 34), write(\"a\", 33, \"late\"))", "[ok, x, too old]", () -> play(write("a", 33, "x"), read("a", 34), write("a", 33, "late")));
        check("play(write(\"a\", 34, \"x\"), write(\"b\", 33, \"y\"))", "[ok, ok]", () -> play(write("a", 34, "x"), write("b", 33, "y")));
        check("play(write(\"a\", 34, \"x\"), write(\"a\", 34, \"y\"), read(\"a\", 33))", "[ok, ok, too old]", () -> play(write("a", 34, "x"), write("a", 34, "y"), read("a", 33)));
        check("play(read(\"c\", 5), write(\"c\", 4, \"x\"), write(\"c\", 5, \"y\"))", "[null, too old, ok]", () -> play(read("c", 5), write("c", 4, "x"), write("c", 5, "y")));
    }
}
