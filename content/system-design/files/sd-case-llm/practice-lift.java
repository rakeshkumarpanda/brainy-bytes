// 8.12 Design an LLM gateway and the path to the GPU
// Assignment: The chair lift with a limited memory. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-lift.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// how many blocks the prompt and the answer need
record Request(int prompt, int answer) {}

static List<Integer> serve(List<Request> requests, int blocks) {
    // your code here
    return List.of(-1);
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
        check("serve(List.of(new Request(2, 1), new Request(2, 2), new Request(2, 1)), 6)", "[1, 2, 3]", () -> serve(List.of(new Request(2, 1), new Request(2, 2), new Request(2, 1)), 6));
        check("serve(List.of(new Request(4, 2), new Request(4, 1), new Request(1, 1)), 6)", "[2, 3, 4]", () -> serve(List.of(new Request(4, 2), new Request(4, 1), new Request(1, 1)), 6));
        check("serve(List.of(new Request(1, 1), new Request(1, 1), new Request(1, 1)), 100)", "[1, 1, 1]", () -> serve(List.of(new Request(1, 1), new Request(1, 1), new Request(1, 1)), 100));
        check("serve(List.of(), 5)", "[]", () -> serve(List.of(), 5));
    }
}
