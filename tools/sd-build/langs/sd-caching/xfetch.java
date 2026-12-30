//@varies The random numbers of Java are others than those of Python, so an average can differ by 0.1 s and the share that is too late by one or two percent. The conclusion is the same.
// Renewing early by chance. Each reader throws a die, and the closer the end, the more likely it renews.
import java.util.Random;

public class Main {
    static final Random random = new Random(4);
    //@ The page takes half a second to build.
    static final double DELTA = 0.5;
    static final int PER_SECOND = 100;      // readers per second

    static double firstRenewal(double beta) {
        double t = -10;                     // seconds before the expiry at 0
        while (t < 0) {
            //@ The rule of XFetch. The logarithm of a number below 1 is negative, so the clock seems to run ahead.
            if (t - DELTA * beta * Math.log(random.nextDouble()) >= 0) return -t;
            t += 1.0 / PER_SECOND;
        }
        return 0;
    }

    public static void main(String[] args) {
        for (double beta : new double[] {0.5, 1, 2}) {
            double sum = 0;
            int late = 0;
            for (int i = 0; i < 500; i++) {
                double early = firstRenewal(beta);
                sum += early;
                //@ Too late means: the renewal began, but there was less than half a second left to finish it.
                if (early < DELTA) late++;
            }
            System.out.printf("beta %.1f: first renewal %.1f s before the end on average, too late in %.0f%% of the cases%n",
                    beta, sum / 500, 100.0 * late / 500);
        }
    }
}
