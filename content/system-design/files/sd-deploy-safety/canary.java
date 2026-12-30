// 7.3 Changing code and settings safely
// Program "canary" in Java, from the Brainy Bytes System Design subject.
// Run it with java canary.java (Java 21 or newer).

// How long must the canary sing before we may believe it?
public class Main {
    static final int TRAFFIC = 100;                  // requests per second for the whole service
    static final double USUAL = 0.005;               // 0.5 percent fail also on good days

    /** Requests until the surplus of errors is three times as large as the usual scatter. */
    static int needed(double bad) {
        return (int) Math.ceil(9 * USUAL * (1 - USUAL) / Math.pow(bad - USUAL, 2));
    }

    public static void main(String[] args) {
        System.out.println("new version   needs      1 % canary   5 % canary  25 % canary   extra errors until then");
        for (double bad : new double[] {0.05, 0.02, 0.01, 0.007}) {
            int n = needed(bad);
            System.out.printf("%5.1f%%   %,8d req", 100 * bad, n);
            for (double share : new double[] {0.01, 0.05, 0.25}) {
                System.out.printf("%9.1f min", n / (TRAFFIC * share) / 60);
            }
            System.out.printf("%12.0f%n", n * (bad - USUAL));
        }

        int n = 200;
        System.out.printf("%nin %d requests of a healthy version we expect %.0f error, give or take %.0f%n",
                n, n * USUAL, Math.sqrt(n * USUAL));
    }
}
