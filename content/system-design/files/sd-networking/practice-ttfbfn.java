// 1.2 Networking that changes designs
// Assignment: Time to first byte. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-ttfbfn.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int ttfb(String stack, int rtt, int serverMs) {
    // your code here
    return 0;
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
        check("ttfb(\"tls12\", 100, 20)", "420", () -> ttfb("tls12", 100, 20));
        check("ttfb(\"tls13\", 80, 20)", "260", () -> ttfb("tls13", 80, 20));
        check("ttfb(\"quic\", 50, 0)", "100", () -> ttfb("quic", 50, 0));
        check("ttfb(\"0rtt\", 80, 20)", "100", () -> ttfb("0rtt", 80, 20));
    }
}
