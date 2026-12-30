//@note The hash of 64 bits is a few lines of its own, so the program needs no package. Long.numberOfLeadingZeros counts the zeros before the first 1.
//@varies The hash function is another one than in Python, so the errors are other ones. The seed is chosen so that they are of a similar size.
import java.util.ArrayList;
import java.util.List;

public class Main {
    static final long SEED = 762;

    /** A hash of 64 bits: FNV-1a, and then the bits are mixed once more. Every seed gives another hash function. */
    static long hash(String text) {
        long h = 0xcbf29ce484222325L ^ SEED;
        for (int i = 0; i < text.length(); i++) h = (h ^ text.charAt(i)) * 0x100000001b3L;
        h = (h ^ h >>> 33) * 0xff51afd7ed558ccdL;
        h = (h ^ h >>> 33) * 0xc4ceb9fe1a85ec53L;
        return h ^ h >>> 33;
    }

    static class HyperLogLog {
        final int b, m;
        final byte[] reg;

        HyperLogLog(int bits) {
            b = bits;
            m = 1 << bits;
            reg = new byte[m];
        }

        void add(String item) {
            long h = hash(item);
            int i = (int) (h >>> (64 - b));                                 // the first b bits choose the register
            int rank = Math.min(Long.numberOfLeadingZeros(h << b), 64 - b) + 1;     // place of the first 1 in the rest
            reg[i] = (byte) Math.max(reg[i], rank);
        }

        long count() {
            double a = 0.7213 / (1 + 1.079 / m), sum = 0;
            int empty = 0;
            for (byte r : reg) {
                sum += Math.pow(2, -r);
                if (r == 0) empty++;
            }
            double e = a * m * m / sum;
            return Math.round(e <= 2.5 * m && empty > 0 ? m * Math.log((double) m / empty) : e);
        }

        HyperLogLog merge(HyperLogLog other) {
            HyperLogLog both = new HyperLogLog(b);
            for (int i = 0; i < m; i++) both.reg[i] = (byte) Math.max(reg[i], other.reg[i]);
            return both;
        }
    }

    public static void main(String[] args) {
        for (int bits : new int[] {7, 11, 14}) {
            HyperLogLog h = new HyperLogLog(bits);
            List<String> line = new ArrayList<>();
            int done = 0;
            for (int n : new int[] {100, 1_000, 10_000, 100_000}) {
                for (; done < n; done++) h.add("visitor" + done);
                line.add(String.format("%+6.2f%%", 100.0 * (h.count() - n) / n));
            }
            System.out.printf("%,6d registers, normal error %.2f%%:  off by %s%n", h.m, 104 / Math.sqrt(h.m), String.join(" ", line));
        }

        HyperLogLog monday = new HyperLogLog(11), tuesday = new HyperLogLog(11);
        for (int i = 0; i < 30_000; i++) {
            monday.add("visitor" + i);
            tuesday.add("visitor" + (i + 20_000));          // 10,000 came on both days
        }
        System.out.println("monday " + monday.count() + "  tuesday " + tuesday.count()
                + "  both days together " + monday.merge(tuesday).count() + " (truth 50000)");
        for (int i = 0; i < 30_000; i++) monday.add("visitor" + i);
        System.out.println("all of monday's visitors once more: " + monday.count());
    }
}
