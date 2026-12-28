//@varies The random numbers of Java are others than those of Python, so an average can differ by a few tenths of a round and the conclusion is the same.
// A piece of news spreads by gossip: each round, everybody who knows it tells a few others at random.
import java.util.ArrayList;
import java.util.List;
import java.util.Random;

public class Main {
    static int rounds(int n, int fanout, double lost, Random random) {
        boolean[] knows = new boolean[n];
        knows[0] = true;
        List<Integer> informed = new ArrayList<>(List.of(0));      // the same news as a list: the machines that know it
        int count = 0;
        while (informed.size() < n) {
            //@ Only those who knew it before this round may tell it. The new ones stand behind them in the list.
            int tellers = informed.size();
            for (int i = 0; i < tellers; i++) {
                for (int other : sample(n, fanout, random)) {
                    if (random.nextDouble() >= lost && !knows[other]) {
                        knows[other] = true;
                        informed.add(other);
                    }
                }
            }
            count++;
        }
        return count;
    }

    /** Choose some different machines out of n. */
    static int[] sample(int n, int count, Random random) {
        int[] chosen = new int[count];
        for (int i = 0; i < count; i++) {
            int one = random.nextInt(n);
            for (int j = 0; j < i; j++) {
                if (chosen[j] == one) {                // we have this one already, draw again
                    one = random.nextInt(n);
                    j = -1;
                }
            }
            chosen[i] = one;
        }
        return chosen;
    }

    public static void main(String[] args) {
        System.out.println("machines   rounds, 3 each   rounds, half of all messages lost   messages for one machine per round");
        for (int n : new int[] {10, 100, 1000, 10_000}) {
            Random random = new Random(3);
            int clean = 0, noisy = 0;
            for (int i = 0; i < 20; i++) clean += rounds(n, 3, 0.0, random);
            for (int i = 0; i < 20; i++) noisy += rounds(n, 3, 0.5, random);
            System.out.printf("%8d %14.1f %22.1f %30d%n", n, clean / 20.0, noisy / 20.0, 3);
        }

        System.out.println("everybody asks everybody, 1000 machines: " + 1000 * 999 + " messages per round");
    }
}
