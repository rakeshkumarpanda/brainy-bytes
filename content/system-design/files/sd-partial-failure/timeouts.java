// 4.1 The trouble with distributed systems
// Program "timeouts" in Java, from the Brainy Bytes System Design subject.
// Run it with java timeouts.java (Java 21 or newer).

// Which timeout is right? 10,000 answers of a healthy server, most of them quick, a few slow.
import java.util.Arrays;
import java.util.Random;

public class Main {
    static double[] answers = new double[10_000];

    static long percentile(double p) {
        return Math.round(answers[(int) (answers.length * p / 100) - 1]);
    }

    public static void main(String[] args) {
        Random random = new Random(2);
        for (int i = 0; i < answers.length; i++) {
            double ms = Math.exp(3 + 0.4 * random.nextGaussian());                  // around 20 ms
            if (random.nextDouble() < 0.01) ms += 100 + 800 * random.nextDouble();  // one in a hundred meets a queue or a pause
            answers[i] = ms;
        }
        Arrays.sort(answers);

        System.out.println("half are done in " + percentile(50) + " ms, 99 percent in " + percentile(99) + " ms, 99.9 percent in " + percentile(99.9) + " ms");
        System.out.println("timeout   healthy answers given up   wait for a dead server, 3 attempts");
        for (int timeout : new int[] {30, 60, 100, 300, 1000, 5000}) {
            long givenUp = Arrays.stream(answers).filter(a -> a > timeout).count();
            double share = 100.0 * givenUp / answers.length;
            System.out.printf("%5d ms   %6d = %5.2f%%            %7.2f s%n", timeout, givenUp, share, 3 * timeout / 1000.0);
        }
    }
}
