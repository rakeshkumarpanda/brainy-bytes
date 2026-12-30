// 1.3 Latency numbers, percentiles and estimation
// Program "fanout" in Java, from the Brainy Bytes System Design subject.
// Run it with java fanout.java (Java 21 or newer).

// The tail at scale: a request waits for its slowest server.
public class Main {
    public static void main(String[] args) {
        double q = 0.01;                                     // one server is slow on 1 percent of requests
        System.out.println("servers   plain   with a second try");
        for (int n : new int[] {1, 10, 50, 100, 500}) {
            double slow = 1 - Math.pow(1 - q, n);            // at least one of n answers is slow
            double hedged = 1 - Math.pow(1 - q * q, n);      // slow only when two servers are slow together
            System.out.printf("%7d  %5.1f%%   %5.1f%%%n", n, 100 * slow, 100 * hedged);
        }
    }
}
