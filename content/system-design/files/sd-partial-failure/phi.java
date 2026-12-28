// 4.1 The trouble with distributed systems
// Program "phi" in Java, from the Brainy Bytes System Design subject.
// Run it with java phi.java (Java 21 or newer).

// The phi detector does not say dead or alive. It says how surprising the silence is.
import java.util.Arrays;

public class Main {
    static final double[] FACTORS = {0.17087277, -0.82215223, 1.48851587, -1.13520398, 0.27886807, -0.18628806, 0.09678418, 0.37409196, 1.00002368, -1.26551223};

    // Twice the share of a bell curve that lies beyond x.
    static double erfc(double x) {
        if (x < 0) return 2 - erfc(-x);
        double t = 1 / (1 + x / 2), sum = 0;
        for (double f : FACTORS) sum = sum * t + f;
        return t * Math.exp(sum - x * x);
    }

    static double phi(double silence, int[] gaps) {
        double mean = Arrays.stream(gaps).average().orElseThrow();
        double spread = Math.sqrt(Arrays.stream(gaps).mapToDouble(g -> (g - mean) * (g - mean)).average().orElseThrow());
        spread = Math.max(spread, 50);                     // never believe that a line is perfect
        double later = 0.5 * erfc((silence - mean) / (spread * Math.sqrt(2)));
        return -Math.log10(later);                         // the logarithm of 0 is -Infinity, so phi becomes Infinity
    }

    public static void main(String[] args) {
        int[] calm = {1000, 990, 1010, 1005, 995, 1000, 1010, 990};     // ms between heartbeats, a good line
        int[] shaky = {700, 1500, 900, 1300, 600, 1400, 1000, 1100};    // the same average, a bad line

        System.out.println("silence   phi on the calm line   phi on the shaky line");
        for (int silence : new int[] {1000, 1100, 1200, 1300, 1500, 2000, 2500}) {
            System.out.printf("%5d ms   %20.1f   %21.1f%n", silence, phi(silence, calm), phi(silence, shaky));
        }
    }
}
