// 1.2 Networking that changes designs
// Assignment: Time to first byte. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-ttfbfn.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int ttfb(String stack, int rtt, int serverMs) {
    int handshake = switch (stack) {
        case "tls12" -> 3;
        case "tls13" -> 2;
        case "quic" -> 1;
        default -> 0;
    };
    return (handshake + 1) * rtt + serverMs;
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
