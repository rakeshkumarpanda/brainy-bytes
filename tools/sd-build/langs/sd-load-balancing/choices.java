//@varies The random numbers of Java are others than those of Python, so the counts differ a little and the conclusion is the same.
// 1,000 requests are placed on 1,000 servers. How full is the fullest server?
import java.util.Arrays;
import java.util.Random;

public class Main {
    static final Random RANDOM = new Random(3);
    static final int N = 1000;

    record Result(int most, long idle) {}

    static Result fullest(int choices) {
        int[] load = new int[N];
        //@ One experiment: place N requests, each time looking at some random servers.
        for (int request = 0; request < N; request++) {
            int best = RANDOM.nextInt(N);
            for (int look = 1; look < choices; look++) {
                int other = RANDOM.nextInt(N);
                //@ Of the servers we looked at, take the one with the fewest requests.
                if (load[other] < load[best]) best = other;
            }
            load[best]++;
        }
        return new Result(Arrays.stream(load).max().orElseThrow(), Arrays.stream(load).filter(n -> n == 0).count());
    }

    // Now the balancer sees only an old picture of the load. It is renewed after every 100 requests.
    static int biggestBurst(String rule) {
        int[] openNow = new int[20];
        int burst = 0;
        for (int round = 0; round < 50; round++) {
            int[] seen = openNow.clone();                      // the picture for the next 100 requests
            int[] got = new int[20];
            //@ All 100 requests of a round use the same old picture.
            for (int request = 0; request < 100; request++) {
                int s = 0;
                if (rule.equals("least busy")) {
                    for (int k = 1; k < 20; k++) {
                        //@ Least busy: the lowest number in the old picture wins, for all 100 of them.
                        if (seen[k] < seen[s]) s = k;
                    }
                } else {
                    int a = RANDOM.nextInt(20);
                    int b = (a + 1 + RANDOM.nextInt(19)) % 20;      // another server than a
                    //@ Two choices: two random servers, then one comparison in the same old picture.
                    s = seen[a] <= seen[b] ? a : b;
                }
                got[s]++;
            }
            for (int k = 0; k < 20; k++) {
                burst = Math.max(burst, got[k]);
                openNow[k] += got[k];
            }
        }
        return burst;
    }

    public static void main(String[] args) {
        System.out.println("look at   fullest server (20 runs)   idle servers");
        for (int choices = 1; choices <= 3; choices++) {
            int least = N, most = 0;
            long idle = 0;
            for (int run = 0; run < 20; run++) {
                Result r = fullest(choices);
                least = Math.min(least, r.most());
                most = Math.max(most, r.most());
                idle += r.idle();
            }
            System.out.printf("%d         %d to %d                     %.0f%%%n", choices, least, most, idle / 20.0 / N * 100);
        }
        System.out.println("20 servers, a fair burst would be 5 requests per server");
        for (String rule : new String[] {"least busy", "two choices"}) {
            System.out.printf("  %-12s biggest burst on one server: %d%n", rule, biggestBurst(rule));
        }
    }
}
