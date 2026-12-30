// 8.14 The low level design round
// Assignment: Settle the debts of a group. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-settle.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Expense(String payer, int cents, List<String> people) {}

static List<List<Object>> settle(List<Expense> expenses) {
    Map<String, Integer> balance = new TreeMap<>();       // a TreeMap goes through the names in the order of the alphabet
    for (Expense e : expenses) {
        balance.merge(e.payer(), e.cents(), Integer::sum);
        int share = e.cents() / e.people().size(), rest = e.cents() % e.people().size();
        for (int i = 0; i < e.people().size(); i++) {
            balance.merge(e.people().get(i), -share - (i < rest ? 1 : 0), Integer::sum);
        }
    }
    List<List<Object>> plan = new ArrayList<>();
    while (true) {
        String poor = null, rich = null;
        for (String p : balance.keySet()) {
            if (poor == null || balance.get(p) < balance.get(poor)) poor = p;
            if (rich == null || balance.get(p) > balance.get(rich)) rich = p;
        }
        if (poor == null || balance.get(rich) == 0) return plan;
        int cents = Math.min(-balance.get(poor), balance.get(rich));
        balance.merge(poor, cents, Integer::sum);
        balance.merge(rich, -cents, Integer::sum);
        plan.add(List.of(poor, rich, cents));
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
        check("settle(List.of(new Expense(\"Ana\", 9000, List.of(\"Ana\", \"Ben\", \"Cem\"))))", "[[Ben, Ana, 3000], [Cem, Ana, 3000]]", () -> settle(List.of(new Expense("Ana", 9000, List.of("Ana", "Ben", "Cem")))));
        check("settle(List.of(new Expense(\"Ana\", 1000, List.of(\"Ana\", \"Ben\", \"Cem\")), new Expense(\"Ben\", 100, List.of(\"Cem\"))))", "[[Cem, Ana, 433], [Ben, Ana, 233]]", () -> settle(List.of(new Expense("Ana", 1000, List.of("Ana", "Ben", "Cem")), new Expense("Ben", 100, List.of("Cem")))));
        check("settle(List.of(new Expense(\"Ana\", 500, List.of(\"Ben\")), new Expense(\"Ben\", 500, List.of(\"Ana\"))))", "[]", () -> settle(List.of(new Expense("Ana", 500, List.of("Ben")), new Expense("Ben", 500, List.of("Ana")))));
        check("settle(List.of(new Expense(\"Ana\", 500, List.of(\"Ben\")), new Expense(\"Ben\", 500, List.of(\"Cem\"))))", "[[Cem, Ana, 500]]", () -> settle(List.of(new Expense("Ana", 500, List.of("Ben")), new Expense("Ben", 500, List.of("Cem")))));
    }
}
