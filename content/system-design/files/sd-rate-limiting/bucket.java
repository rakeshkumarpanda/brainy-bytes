// 2.6 Rate limiting and load shedding
// Program "bucket" in Java, from the Brainy Bytes System Design subject.
// Run it with java bucket.java (Java 21 or newer).

// A token bucket without a clock that ticks. The tokens are worked out when a request comes.
public class Main {
    static class Bucket {
        final double size, rate;
        double tokens, last = 0;

        Bucket(double size, double perSecond) {
            this.size = size;
            this.rate = perSecond;
            this.tokens = size;                                 // a new customer starts with a full bucket
        }

        boolean allow(double now) {
            double gained = (now - last) * rate;
            tokens = Math.min(size, tokens + gained);           // never more than the bucket can hold
            last = now;
            if (tokens >= 1) {
                tokens -= 1;
                return true;
            }
            return false;
        }
    }

    public static void main(String[] args) {
        Bucket bucket = new Bucket(4, 0.5);
        for (double now : new double[] {0, 0, 0, 0, 0, 1, 2, 2.5, 4, 20, 20}) {
            boolean ok = bucket.allow(now);
            System.out.printf("second %4.1f: %s   %.2f tokens left%n", now, ok ? "yes" : "no ", bucket.tokens);
        }
    }
}
