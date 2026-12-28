// 8.7 Design payments, a wallet and a stock exchange
// Program "book" in Java, from the Brainy Bytes System Design subject.
// Run it with java book.java (Java 21 or newer).

// A small stock exchange: best price first, and at the same price whoever came first.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.PriorityQueue;

public class Main {
    record Offer(int key, int number, String who, int shares) {
        @Override public String toString() { return "(" + who + ", " + Math.abs(key) + ", " + shares + ")"; }
    }

    static final Comparator<Offer> BEST_FIRST = Comparator.comparingInt(Offer::key).thenComparingInt(Offer::number);
    static final PriorityQueue<Offer> buys = new PriorityQueue<>(BEST_FIRST);     // two heaps, the best offer is always on top
    static final PriorityQueue<Offer> sells = new PriorityQueue<>(BEST_FIRST);
    static int number = 0;

    static void order(String side, String who, int price, int shares) {
        number++;                                        // the place in the line
        boolean buying = side.equals("buy");
        var mine = buying ? buys : sells;
        var other = buying ? sells : buys;
        while (shares > 0 && !other.isEmpty()) {
            Offer top = other.peek();
            int best = Math.abs(top.key());
            if (buying ? price < best : price > best) break;   // the prices do not meet
            int n = Math.min(shares, top.shares());
            System.out.println("   trade: " + n + " shares at " + best + " between " + who + " and " + top.who());
            shares -= n;
            other.poll();
            if (top.shares() > n) other.add(new Offer(top.key(), top.number(), top.who(), top.shares() - n));
        }
        if (shares > 0) mine.add(new Offer(buying ? -price : price, number, who, shares));
    }

    static List<Offer> sorted(PriorityQueue<Offer> heap) {
        var offers = new ArrayList<>(heap);
        offers.sort(BEST_FIRST);
        return offers;
    }

    public static void main(String[] args) {
        for (String line : List.of("sell Asha 101 50", "sell Bela 100 30", "sell Chen 100 40", "buy Dev 99 20", "buy Esha 101 90", "sell Fay 98 30")) {
            String[] part = line.split(" ");
            System.out.println(line);
            order(part[0], part[1], Integer.parseInt(part[2]), Integer.parseInt(part[3]));
        }
        System.out.println("left to buy:  " + sorted(buys));
        System.out.println("left to sell: " + sorted(sells));
    }
}
