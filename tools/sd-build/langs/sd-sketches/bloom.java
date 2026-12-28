//@note The hash of 64 bits is a few lines of its own, so the program needs no package. The method places cuts it into two numbers of 32 bits.
//@varies The hash function is another one than in Python, so the false alarms differ a little. The sizes and the conclusions are the same.
public class Main {
    static final long SEED = 1;

    /** A hash of 64 bits: FNV-1a, and then the bits are mixed once more. Every seed gives another hash function. */
    static long hash(String text) {
        long h = 0xcbf29ce484222325L ^ SEED;
        for (int i = 0; i < text.length(); i++) h = (h ^ text.charAt(i)) * 0x100000001b3L;
        h = (h ^ h >>> 33) * 0xff51afd7ed558ccdL;
        h = (h ^ h >>> 33) * 0xc4ceb9fe1a85ec53L;
        return h ^ h >>> 33;
    }

    static class Bloom {
        final int m, k;
        final byte[] bits;

        Bloom(int keys, double error) {
            m = (int) Math.ceil(-keys * Math.log(error) / Math.pow(Math.log(2), 2));     // bits
            k = (int) Math.max(1, Math.round((double) m / keys * Math.log(2)));          // hash functions
            bits = new byte[m / 8 + 1];
        }

        int[] places(String key) {
            long h = hash(key), a = h >>> 32, b = h & 0xffffffffL | 1;
            int[] places = new int[k];
            for (int i = 0; i < k; i++) places[i] = (int) ((a + i * b) % m);    // two hashes make as many as we need
            return places;
        }

        void add(String key) {
            for (int p : places(key)) bits[p >> 3] |= (byte) (1 << (p & 7));
        }

        boolean contains(String key) {
            for (int p : places(key)) {
                if ((bits[p >> 3] >> (p & 7) & 1) == 0) return false;
            }
            return true;
        }

        /** The share of the bits that are on. */
        double full() {
            int on = 0;
            for (byte b : bits) on += Integer.bitCount(b & 0xff);
            return (double) on / m;
        }
    }

    public static void main(String[] args) {
        int n = 20_000;
        for (double error : new double[] {0.1, 0.01, 0.001}) {
            Bloom f = new Bloom(n, error);
            for (int i = 0; i < n; i++) f.add("user" + i + "@example.com");
            int forgotten = 0, wrong = 0;
            for (int i = 0; i < n; i++) {
                if (!f.contains("user" + i + "@example.com")) forgotten++;
                if (f.contains("stranger" + i + "@example.com")) wrong++;
            }
            System.out.printf("wanted %5.1f%%: %4.1f bits a key, %2d hashes, %4.1f KB, %.0f%% full, forgotten %d, false alarms %.2f%%%n",
                    100 * error, (double) f.m / n, f.k, f.bits.length / 1000.0, 100 * f.full(), forgotten, 100.0 * wrong / n);
        }

        Bloom f = new Bloom(n, 0.01);              // the same filter, and far more keys than planned
        for (int i = 1; i <= 4 * n; i++) {
            f.add("user" + i + "@example.com");
            if (i % n == 0) {
                int wrong = 0;
                for (int s = 0; s < 5000; s++) {
                    if (f.contains("stranger" + s + "@example.com")) wrong++;
                }
                System.out.printf("%,d keys in a filter for 20,000: false alarms %.1f%%%n", i, 100.0 * wrong / 5000);
            }
        }
    }
}
