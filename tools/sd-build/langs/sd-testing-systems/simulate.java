//@varies The random numbers are others than those of Python. Here 9 of the 300 worlds are wrong, and the first of them has the seed 8. The diary shows the same mistake, payment 2 comes for the second time after payment 3.
// A whole small world in one program: a client, a bank, and a network that loses, delays and doubles. One seed rules it.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.PriorityQueue;
import java.util.Random;
import java.util.Set;
import java.util.stream.IntStream;

public class Main {
    record Event(double time, String to, String kind, int payment) {}

    static class World {
        private final Random rng;
        private final PriorityQueue<Event> events = new PriorityQueue<>(Comparator.comparingDouble(Event::time));
        private final Set<Integer> seen = new HashSet<>(), confirmed = new HashSet<>();
        private double clock = 0;
        private int balance = 100, last = 0;

        World(int seed) {
            rng = new Random(seed);
        }

        void send(String to, String kind, int payment) {
            double chance = rng.nextDouble();
            int copies = chance < 0.02 ? 0 : chance < 0.98 ? 1 : 2;         // lost, delivered, or delivered twice
            for (int i = 0; i < copies; i++) {
                events.add(new Event(clock + 0.01 + rng.nextDouble() * 0.89, to, kind, payment));
            }
        }

        void later(double seconds, int payment) {
            events.add(new Event(clock + seconds, "client", "pay", payment));
        }

        int run(boolean rememberAll, List<String> log) {
            for (int payment = 1; payment <= 3; payment++) later(payment, payment);     // three payments of 10
            while (!events.isEmpty() && clock < 60) {
                Event e = events.poll();                                    // the clock jumps to the next event
                clock = e.time();
                int payment = e.payment();
                log.add(String.format("%6.2f s  %-6s %s %d", clock, e.to(), e.kind(), payment));
                if (e.kind().equals("pay") && !confirmed.contains(payment)) {
                    send("bank", "take", payment);
                    later(2, payment);                                      // no answer after two seconds: once more
                } else if (e.kind().equals("done")) {
                    confirmed.add(payment);
                } else if (e.kind().equals("take")) {
                    boolean known = rememberAll ? seen.contains(payment) : payment == last;
                    if (!known) balance -= 10;
                    seen.add(payment);
                    last = payment;
                    send("client", "done", payment);
                }
            }
            return balance;
        }
    }

    static final int SEEDS = 300;

    static List<Integer> wrong(boolean rememberAll) {
        return IntStream.range(0, SEEDS).boxed()
            .filter(seed -> new World(seed).run(rememberAll, new ArrayList<>()) != 70)
            .toList();
    }

    public static void main(String[] args) {
        var bad = wrong(false);
        int first = bad.get(0);
        System.out.println("the bank remembers the last payment: " + bad.size() + " of " + SEEDS + " worlds are wrong, first seed " + first);
        var diary = new ArrayList<String>();
        System.out.println("seed " + first + " again: " + new World(first).run(false, diary)
            + " and again: " + new World(first).run(false, new ArrayList<>()));
        for (String line : diary) {
            if (line.contains("take")) System.out.println(line);
        }
        System.out.println("the bank remembers all payments: " + wrong(true).size() + " wrong");
    }
}
