//@note Java has a finished tool for this, the library jqwik.
//@varies The random bills are others than those of Python. Here the first bill that fails has 33,290 cents for 9 people, and the simplest case after 17 steps is the same. The seed with which the tester gets stuck is 2 here, and it stops at 325 cents for two people.
// A small tester for properties. It invents inputs, and when one fails it looks for the simplest one that still fails.
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Optional;
import java.util.Random;
import java.util.function.Function;

public class Main {
    record Bill(int cents, int people) {}

    static List<Integer> split(Bill b) {                                   // the code under test: share a bill
        return Collections.nCopies(b.people(), b.cents() / b.people());
    }

    static List<Integer> splitFair(Bill b) {
        int part = b.cents() / b.people(), rest = b.cents() % b.people();
        var parts = new ArrayList<Integer>();
        for (int i = 0; i < b.people(); i++) parts.add(i < rest ? part + 1 : part);
        return parts;
    }

    static boolean nothingLost(Function<Bill, List<Integer>> f, Bill b) {   // the property, true for every bill
        var parts = f.apply(b);
        int sum = parts.stream().mapToInt(part -> part).sum();
        return sum == b.cents() && Collections.max(parts) - Collections.min(parts) <= 1;
    }

    static List<Bill> simpler(Bill b) {
        var ideas = new ArrayList<Bill>();
        for (int c : new int[] {0, b.cents() / 2, b.cents() - 1}) {
            if (0 <= c && c < b.cents()) ideas.add(new Bill(c, b.people()));
        }
        for (int p : new int[] {b.people() / 2, b.people() - 1}) {
            if (1 <= p && p < b.people()) ideas.add(new Bill(b.cents(), p));
        }
        return ideas;
    }

    static Optional<Bill> simplerThatFails(Function<Bill, List<Integer>> f, Bill b) {
        return simpler(b).stream().filter(s -> !nothingLost(f, s)).findFirst();
    }

    static String hunt(Function<Bill, List<Integer>> f, int runs, int seed) {
        var rng = new Random(seed);
        for (int i = 1; i <= runs; i++) {
            var bill = new Bill(rng.nextInt(100_001), 1 + rng.nextInt(20));
            if (nothingLost(f, bill)) continue;
            System.out.println("  try " + i + ": fails for (" + bill.cents() + ", " + bill.people() + ")");
            int steps = 0;
            for (var next = simplerThatFails(f, bill); next.isPresent(); next = simplerThatFails(f, bill)) {
                bill = next.get();
                steps++;
            }
            return "simplest case after " + steps + " steps: (" + bill.cents() + ", " + bill.people() + ") gives " + f.apply(bill);
        }
        return runs + " bills, no failure";
    }

    public static void main(String[] args) {
        System.out.println("two examples by hand: " + split(new Bill(100, 4)) + " " + split(new Bill(90, 3)));
        System.out.println("split:");
        System.out.println("  " + hunt(Main::split, 100, 1));
        System.out.println("split_fair:");
        System.out.println("  " + hunt(Main::splitFair, 100, 1));
    }
}
