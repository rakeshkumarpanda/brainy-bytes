// 1.3 Latency numbers, percentiles and estimation
// Program "queueing" in Java, from the Brainy Bytes System Design subject.
// Run it with java queueing.java (Java 21 or newer).

// Why servers slow down long before 100 percent busy. A simple queue (M/M/1):
// time in system W = service time / (1 - utilisation)
public class Main {
    public static void main(String[] args) {
        double serviceMs = 10;
        for (double busy : new double[] {0.10, 0.50, 0.70, 0.80, 0.90, 0.95, 0.99}) {
            double w = serviceMs / (1 - busy);
            System.out.printf("%3.0f%% busy -> a request spends %6.0f ms inside (%4.0f x the work)%n", 100 * busy, w, w / serviceMs);
        }
    }
}
