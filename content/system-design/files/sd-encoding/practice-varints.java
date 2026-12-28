// 3.4 Encoding and schema evolution
// Assignment: Varints in both directions. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-varints.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static byte[] encode(int... numbers) {
    // your code here
    return new byte[0];
}

// a byte of Java has a sign, and b & 0xff gives a number from 0 to 255
static List<Integer> decode(byte[] data) {
    // your code here. Throw an IllegalArgumentException if the data ends inside a number
    return List.of();
}

// writes the bytes as text for the tests
static String hex(byte[] data) {
    StringBuilder text = new StringBuilder();
    for (byte b : data) text.append(String.format("%02x", b & 0xff));
    return text.toString();
}

static Object safe(byte[] data) {
    try {
        return decode(data);
    } catch (IllegalArgumentException e) {
        return "broken";
    }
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
        check("hex(encode(150))", "9601", () -> hex(encode(150)));
        check("hex(encode(0, 127, 128))", "007f8001", () -> hex(encode(0, 127, 128)));
        check("decode(encode(5, 300, 2_000_000, 0))", "[5, 300, 2000000, 0]", () -> decode(encode(5, 300, 2_000_000, 0)));
        check("safe(new byte[] {(byte) 0x96})", "broken", () -> safe(new byte[] {(byte) 0x96}));
        check("decode(new byte[0])", "[]", () -> decode(new byte[0]));
    }
}
