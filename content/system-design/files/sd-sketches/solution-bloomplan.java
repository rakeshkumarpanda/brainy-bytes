// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Size a Bloom filter. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-bloomplan.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// The number of bits and the number of hash functions. The tests print it with toString.
record Plan(long m, long k) {
    public String toString() {
        return "(" + m + ", " + k + ")";
    }
}

static Plan plan(long keys, double error) {
    double ln2 = Math.log(2);
    long m = (long) Math.ceil(-keys * Math.log(error) / (ln2 * ln2));
    return new Plan(m, Math.max(1, Math.round((double) m / keys * ln2)));
}

static double alarms(long m, long k, long keys) {
    double share = Math.pow(1 - Math.exp(-(double) k * keys / m), k);
    return Math.round(share * 10_000) / 10_000.0;
}

static long tooFull(long m, long k, long keys, double limit) {
    long n = keys;
    while (alarms(m, k, n) <= limit) n += keys;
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
        check("plan(1000, 0.01)", "(9586, 7)", () -> plan(1000, 0.01));
        check("plan(1000, 0.9).k()", "1", () -> plan(1000, 0.9).k());
        check("alarms(10000, 7, 1000)", "0.0082", () -> alarms(10000, 7, 1000));
        check("alarms(16, 2, 3)", "0.0978", () -> alarms(16, 2, 3));
        check("tooFull(9586, 7, 1000, 0.1)", "2000", () -> tooFull(9586, 7, 1000, 0.1));
        check("tooFull(9586, 7, 1000, 0.5)", "4000", () -> tooFull(9586, 7, 1000, 0.5));
    }
}
