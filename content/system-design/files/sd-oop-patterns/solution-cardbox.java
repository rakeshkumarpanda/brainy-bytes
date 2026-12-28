// 8.13 Object oriented design and patterns
// Assignment: A card with a daily limit. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-cardbox.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static class LimitCard {
    private final int limit;
    private int cents, today = 0;

    LimitCard(int cents, int limit) {
        this.cents = cents;
        this.limit = limit;
    }

    boolean topUp(int amount) {
        if (amount <= 0) return false;
        cents += amount;
        return true;
    }

    boolean pay(int amount) {
        if (amount <= 0 || amount > cents || today + amount > limit) return false;
        cents -= amount;
        today += amount;
        return true;
    }

    void newDay() { today = 0; }

    int balance() { return cents; }
}

// a step without an amount has the amount 0
record Step(String name, int amount) {}

static List<Object> play(LimitCard card, List<Step> steps) {
    List<Object> answers = new ArrayList<>();
    for (Step step : steps) {
        switch (step.name()) {
            case "topUp" -> answers.add(card.topUp(step.amount()));
            case "pay" -> answers.add(card.pay(step.amount()));
            case "balance" -> answers.add(card.balance());
            default -> {
                card.newDay();
                answers.add(null);
            }
        }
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
        check("play(new LimitCard(2000, 800), List.of(new Step(\"pay\", 650), new Step(\"pay\", 250), new Step(\"pay\", 150), new Step(\"balance\", 0)))", "[true, false, true, 1200]", () -> play(new LimitCard(2000, 800), List.of(new Step("pay", 650), new Step("pay", 250), new Step("pay", 150), new Step("balance", 0))));
        check("play(new LimitCard(2000, 800), List.of(new Step(\"pay\", 800), new Step(\"pay\", 1), new Step(\"newDay\", 0), new Step(\"pay\", 800), new Step(\"balance\", 0)))", "[true, false, null, true, 400]", () -> play(new LimitCard(2000, 800), List.of(new Step("pay", 800), new Step("pay", 1), new Step("newDay", 0), new Step("pay", 800), new Step("balance", 0))));
        check("play(new LimitCard(100, 800), List.of(new Step(\"pay\", 200), new Step(\"pay\", -5), new Step(\"topUp\", -5), new Step(\"topUp\", 200), new Step(\"pay\", 300), new Step(\"balance\", 0)))", "[false, false, false, true, true, 0]", () -> play(new LimitCard(100, 800), List.of(new Step("pay", 200), new Step("pay", -5), new Step("topUp", -5), new Step("topUp", 200), new Step("pay", 300), new Step("balance", 0))));
    }
}
