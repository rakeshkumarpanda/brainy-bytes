// 8.14 The low level design round
// Assignment: Settle the debts of a group. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-settle.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Expense(String payer, int cents, List<String> people) {}

static List<List<Object>> settle(List<Expense> expenses) {
    // your code here. A payment is List.of(from, to, cents)
    return List.of(List.of("", "", 0));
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
        check("settle(List.of(new Expense(\"Ana\", 9000, List.of(\"Ana\", \"Ben\", \"Cem\"))))", "[[Ben, Ana, 3000], [Cem, Ana, 3000]]", () -> settle(List.of(new Expense("Ana", 9000, List.of("Ana", "Ben", "Cem")))));
        check("settle(List.of(new Expense(\"Ana\", 1000, List.of(\"Ana\", \"Ben\", \"Cem\")), new Expense(\"Ben\", 100, List.of(\"Cem\"))))", "[[Cem, Ana, 433], [Ben, Ana, 233]]", () -> settle(List.of(new Expense("Ana", 1000, List.of("Ana", "Ben", "Cem")), new Expense("Ben", 100, List.of("Cem")))));
        check("settle(List.of(new Expense(\"Ana\", 500, List.of(\"Ben\")), new Expense(\"Ben\", 500, List.of(\"Ana\"))))", "[]", () -> settle(List.of(new Expense("Ana", 500, List.of("Ben")), new Expense("Ben", 500, List.of("Ana")))));
        check("settle(List.of(new Expense(\"Ana\", 500, List.of(\"Ben\")), new Expense(\"Ben\", 500, List.of(\"Cem\"))))", "[[Cem, Ana, 500]]", () -> settle(List.of(new Expense("Ana", 500, List.of("Ben")), new Expense("Ben", 500, List.of("Cem")))));
    }
}
