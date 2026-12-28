// 4.2 Time, order and unique ids
// Program "snowflake" in Java, from the Brainy Bytes System Design subject.
// Run it with java snowflake.java (Java 21 or newer).

// A maker of ids in the way of Snowflake: 41 bits of time, 10 bits of machine, 12 bits of counter.
public class Main {
    static final long EPOCH = 1_700_000_000_000L;         // our own year zero, in milliseconds

    static class Maker {
        private final int machine;
        private long last = -1;
        private int n = 0;

        Maker(int machine) {
            this.machine = machine;
        }

        long make(long now) {
            if (now < last) {
                throw new IllegalStateException("the clock went back by " + (last - now) + " ms, no id");
            }
            if (now == last) {
                n++;
                if (n == 4096) throw new IllegalStateException("4096 ids in one millisecond, wait for the next");
            } else {
                last = now;
                n = 0;
            }
            return (now - EPOCH) << 22 | (long) machine << 12 | n;
        }
    }

    static String read(long id) {
        return "time " + (id >> 22) + ", machine " + (id >> 12 & 1023) + ", counter " + (id & 4095);
    }

    public static void main(String[] args) {
        Maker m = new Maker(7);
        long t = EPOCH + 5;
        for (long now : new long[] {t, t, t + 1}) {
            long x = m.make(now);
            System.out.printf("%12d  = %s%n", x, read(x));
        }
        long other = new Maker(8).make(t + 1);
        System.out.printf("%12d  = %s   from machine 8%n", other, read(other));
        try {
            m.make(t - 20);
        } catch (IllegalStateException e) {
            System.out.println("refused: " + e.getMessage());
        }
        System.out.printf("years until 41 bits are used up: %.1f%n", Math.pow(2, 41) / 1000 / 86400 / 365.25);
        System.out.println("ids per second from one machine, at most: " + 4096 * 1000);
    }
}
