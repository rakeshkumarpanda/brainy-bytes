//@varies The random numbers of Java are others than those of Python, so the shares differ by about one percent and the conclusion is the same.
// Five servers, no leader. How often does the first try elect one, and how long is the gap?
import java.util.Arrays;
import java.util.Random;

public class Main {
    static final int SERVERS = 5;

    record Try(boolean elected, double time) {}

    static double uniform(double low, double high, Random random) {
        return low + random.nextDouble() * (high - low);
    }

    /** Timers run out at random moments. Whoever is first asks for votes. */
    static Try firstTry(int low, int high, int travel, Random random) {
        double[] timers = new double[SERVERS];
        for (int i = 0; i < SERVERS; i++) timers[i] = uniform(low, high, random);
        Arrays.sort(timers);
        double first = timers[0];
        int candidates = 0;                            // the servers that had not heard of the first one yet
        while (candidates < SERVERS && timers[candidates] <= first + travel) candidates++;
        int[] votes = new int[candidates];
        Arrays.fill(votes, 1);                         // each candidate votes for itself
        for (int voter = candidates; voter < SERVERS; voter++) {
            //@ The question of every candidate travels for a random time. The one that arrives first gets the vote.
            int choice = 0;
            double earliest = Double.MAX_VALUE;
            for (int c = 0; c < candidates; c++) {
                double arrives = timers[c] + uniform(0.5, 1.5, random) * travel;
                if (arrives < earliest) {
                    earliest = arrives;
                    choice = c;
                }
            }
            votes[choice]++;
        }
        return new Try(Arrays.stream(votes).max().getAsInt() >= 3, first + 2 * travel);
    }

    public static void main(String[] args) {
        System.out.println("timer range     elected at the first try   average time");
        int low = 150, tries = 10_000;
        for (int high : new int[] {150, 155, 175, 200, 300}) {
            Random random = new Random(7);
            int good = 0;
            double time = 0;
            for (int i = 0; i < tries; i++) {
                Try t = firstTry(low, high, 10, random);
                if (t.elected()) good++;
                time += t.time();
            }
            System.out.printf("%d to %d ms   %21.1f%%   %9.0f ms%n", low, high, 100.0 * good / tries, time / tries);
        }
    }
}
