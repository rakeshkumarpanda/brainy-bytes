// 4.1 The trouble with distributed systems
// Assignment: A bank that recognises repeated requests. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-dedupe.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Call(String key, int amount, int now) {}

static class Bank {
    record Done(int at, int amount, int answer) {}

    int balance;
    final int keep;
    final Map<String, Done> done = new HashMap<>();

    Bank(int balance, int keep) {
        this.balance = balance;
        this.keep = keep;
    }

    // Returns the new balance as a text, or "key reused" or "refused".
    String pay(String key, int amount, int now) {
        Done old = done.get(key);
        if (old != null && now - old.at() <= keep) {
            return amount == old.amount() ? "" + old.answer() : "key reused";
        }
        if (amount > balance) return "refused";
        balance -= amount;
        done.put(key, new Done(now, amount, balance));
        return "" + balance;
    }
}

static List<String> play(int balance, int keep, Call... calls) {
    Bank bank = new Bank(balance, keep);
    List<String> answers = new ArrayList<>();
    for (Call c : calls) answers.add(bank.pay(c.key(), c.amount(), c.now()));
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
        check("play(1000, 60, new Call(\"a\", 100, 0), new Call(\"a\", 100, 5), new Call(\"b\", 100, 6))", "[900, 900, 800]", () -> play(1000, 60, new Call("a", 100, 0), new Call("a", 100, 5), new Call("b", 100, 6)));
        check("play(1000, 60, new Call(\"a\", 100, 0), new Call(\"b\", 50, 1), new Call(\"a\", 100, 2))", "[900, 850, 900]", () -> play(1000, 60, new Call("a", 100, 0), new Call("b", 50, 1), new Call("a", 100, 2)));
        check("play(1000, 60, new Call(\"a\", 100, 0), new Call(\"a\", 200, 5))", "[900, key reused]", () -> play(1000, 60, new Call("a", 100, 0), new Call("a", 200, 5)));
        check("play(50, 60, new Call(\"a\", 100, 0), new Call(\"a\", 40, 1), new Call(\"a\", 40, 2))", "[refused, 10, 10]", () -> play(50, 60, new Call("a", 100, 0), new Call("a", 40, 1), new Call("a", 40, 2)));
        check("play(1000, 60, new Call(\"a\", 100, 0), new Call(\"a\", 100, 60), new Call(\"a\", 100, 61))", "[900, 900, 800]", () -> play(1000, 60, new Call("a", 100, 0), new Call("a", 100, 60), new Call("a", 100, 61)));
    }
}
