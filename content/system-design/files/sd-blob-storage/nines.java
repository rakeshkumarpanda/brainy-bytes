// 2.4 Object and blob storage
// Program "nines" in Java, from the Brainy Bytes System Design subject.
// Run it with java nines.java (Java 21 or newer).

// How likely is it to lose one object in a year? All disks fail independently here, which is too kind.
public class Main {
    static final double FAIL = 0.02;                            // 2 of 100 disks die in a year

    record Plan(String name, int pieces, int mayLose, double space) {}

    // In how many ways can k things be picked out of n?
    static double choose(int n, int k) {
        double ways = 1;
        for (int i = 1; i <= k; i++) ways = ways * (n - k + i) / i;
        return ways;
    }

    static double loss(int pieces, int mayLose, int repairHours) {
        double window = FAIL * repairHours / 8760;              // chance that one given disk dies during a repair
        double first = pieces * FAIL;                           // some disk of the group dies first
        return first * choose(pieces - 1, mayLose) * Math.pow(window, mayLose);
    }

    public static void main(String[] args) {
        Plan[] plans = {
            new Plan("one copy", 1, 0, 1.0), new Plan("two copies", 2, 1, 2.0), new Plan("three copies", 3, 2, 3.0),
            new Plan("4 + 2 pieces", 6, 2, 1.5), new Plan("10 + 4 pieces", 14, 4, 1.4)};
        System.out.println("way to store     space  repair 1 day  repair 1 hour");
        for (Plan p : plans) {
            double day = loss(p.pieces(), p.mayLose(), 24), hour = loss(p.pieces(), p.mayLose(), 1);
            int nines = (int) -Math.log10(day);
            System.out.printf("%-16s %5.1f  %12.0e  %13.0e   about %d nines%n", p.name(), p.space(), day, hour, nines);
        }
    }
}
