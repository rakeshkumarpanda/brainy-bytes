// 8.7 Design payments, a wallet and a stock exchange
// Assignment: Eat through the order book. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-buy.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Offer(int price, int number, int shares) {}

record Trade(int number, int shares, int price) {
    @Override public String toString() { return "(" + number + ", " + shares + ", " + price + ")"; }
}

static List<Trade> buy(List<Offer> sells, int shares, int limit) {
    List<Trade> trades = new ArrayList<>();
    List<Offer> sorted = new ArrayList<>(sells);
    sorted.sort(Comparator.comparingInt(Offer::price).thenComparingInt(Offer::number));
    for (Offer offer : sorted) {
        if (offer.price() > limit || shares == 0) break;
        int n = Math.min(shares, offer.shares());
        trades.add(new Trade(offer.number(), n, offer.price()));
        shares -= n;
    }
    return trades;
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
        check("buy(List.of(new Offer(102, 1, 5), new Offer(101, 2, 3), new Offer(101, 3, 4)), 5, 101)", "[(2, 3, 101), (3, 2, 101)]", () -> buy(List.of(new Offer(102, 1, 5), new Offer(101, 2, 3), new Offer(101, 3, 4)), 5, 101));
        check("buy(List.of(new Offer(103, 1, 4), new Offer(101, 2, 3), new Offer(102, 3, 5)), 10, 103)", "[(2, 3, 101), (3, 5, 102), (1, 2, 103)]", () -> buy(List.of(new Offer(103, 1, 4), new Offer(101, 2, 3), new Offer(102, 3, 5)), 10, 103));
        check("buy(List.of(new Offer(105, 1, 5), new Offer(104, 2, 2)), 6, 100)", "[]", () -> buy(List.of(new Offer(105, 1, 5), new Offer(104, 2, 2)), 6, 100));
    }
}
