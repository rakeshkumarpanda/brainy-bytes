//@note MessageDigest of the Java library calculates the hash, and a ByteBuffer reads its first four bytes as a number. The number has 42 bits, so it needs a long.
// From a counter to codes that show no order: write the number in base 62, after shuffling it with a secret.
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

public class Main {
    static final String LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
    static final long SPACE = (long) Math.pow(62, 7);           // all codes with seven characters
    static final long HALF = 1 << 21;
    static final String SECRET = "keep me in the vault";
    static final int[] FORWARD = {0, 1, 2, 3}, BACKWARD = {3, 2, 1, 0};

    static String base62(long number, int length) {
        var out = new StringBuilder();
        for (int i = 0; i < length; i++) {
            out.append(LETTERS.charAt((int) (number % 62)));
            number /= 62;
        }
        return out.reverse().toString();
    }

    static long mix(int step, long half, String secret) {
        String text = secret + "/" + step + "/" + half;
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(text.getBytes());
            return Integer.toUnsignedLong(ByteBuffer.wrap(hash).getInt()) % HALF;
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                 // every Java has SHA-256
        }
    }

    /** A Feistel network: every number below 2**42 gets a different number below 2**42. */
    static long shuffle(long number, String secret, int[] rounds) {
        long left = number / HALF, right = number % HALF;
        for (int step : rounds) {
            long mixed = left ^ mix(step, right, secret);
            left = right;
            right = mixed;
        }
        return right * HALF + left;                             // the halves change places once more
    }

    static long code(long number, String secret) {
        number = shuffle(number, secret, FORWARD);
        while (number >= SPACE) number = shuffle(number, secret, FORWARD);      // 2**42 is a little larger than 62**7
        return number;
    }

    public static void main(String[] args) {
        System.out.println("125 in base 62: " + base62(125, 2) + " because 125 = 2 x 62 + 1");
        System.out.println("number        plain     shuffled");
        for (int n : new int[] {1_000_001, 1_000_002, 1_000_003}) {
            System.out.printf("%9d   %s      %s%n", n, base62(n, 7), base62(code(n, SECRET), 7));
        }
        long back = shuffle(code(1_000_003, SECRET), SECRET, BACKWARD);         // the rounds in the other order
        while (back >= SPACE) back = shuffle(back, SECRET, BACKWARD);
        System.out.println("with the secret we get back: " + back);
    }
}
