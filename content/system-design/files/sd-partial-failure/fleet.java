// 4.1 The trouble with distributed systems
// Program "fleet" in Java, from the Brainy Bytes System Design subject.
// Run it with java fleet.java (Java 21 or newer).

// How often is everything healthy at the same time? One machine is down 0.1 percent of the time.
public class Main {
    public static void main(String[] args) {
        double down = 0.001;
        System.out.println("machines   all healthy   something is broken   broken on average");
        for (int n : new int[] {1, 10, 100, 1000, 10000}) {
            double allOk = Math.pow(1 - down, n);
            System.out.printf("%8d   %10.2f%%   %18.2f%%   %17.3f%n", n, 100 * allOk, 100 * (1 - allOk), n * down);
        }

        // the same question for one request that must touch several machines, one after the other
        System.out.println();
        for (int touched : new int[] {1, 5, 20}) {
            System.out.printf("a request that needs %2d machines succeeds %.2f%% of the time%n", touched, 100 * Math.pow(1 - down, touched));
        }
    }
}
