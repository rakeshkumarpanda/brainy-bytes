// 8.1 URL shortener and pastebin
// Assignment: Numbers to codes and back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-base62.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static final String LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

static String encode(long n) {
    StringBuilder out = new StringBuilder();
    do {
        out.append(LETTERS.charAt((int) (n % 62)));
        n /= 62;
    } while (n > 0);
    return out.reverse().toString();
}

static Long decode(String code) {
    if (code.isEmpty()) return null;
    long n = 0;
    for (char c : code.toCharArray()) {
        int value = LETTERS.indexOf(c);
        if (value < 0) return null;
        n = n * 62 + value;
    }
    return n;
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
        check("encode(125)", "21", () -> encode(125));
        check("encode(0)", "0", () -> encode(0));
        check("decode(\"21\")", "125", () -> decode("21"));
        check("decode(encode(6000000000L)) == 6000000000L", "true", () -> decode(encode(6000000000L)) == 6000000000L);
        check("decode(\"a-b\")", "null", () -> decode("a-b"));
        check("decode(\"\")", "null", () -> decode(""));
    }
}
