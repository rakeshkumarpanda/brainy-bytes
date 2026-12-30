//@note The machines are numbered from 0 to 7, so a plain list of eight numbers does the work of the Counter. The last four bytes of the md5 are enough for the remainder of a division by 8.
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import java.util.stream.IntStream;

public class Main {
    static final int MACHINES = 8;
    //@ An assumed limit of one machine for this example.
    static final int LIMIT = 2000;                  // what one machine can take in a second

    static int machine(String key) {
        try {
            byte[] sum = MessageDigest.getInstance("MD5").digest(key.getBytes());
            return Integer.remainderUnsigned(ByteBuffer.wrap(sum).getInt(12), MACHINES);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);     // every Java has MD5
        }
    }

    public static void main(String[] args) {
        // writes in one second: 7,000 for ordinary channels, one each, and 3,000 for one channel with a famous match
        for (int pieces : new int[] {1, 4, 16, 64}) {
            int[] load = new int[MACHINES];
            for (int i = 0; i < 7000; i++) load[machine("channel-" + i)]++;
            //@ The salt. Piece number n modulo pieces.
            for (int n = 0; n < 3000; n++) load[machine("final#" + n % pieces)]++;
            //@ On how many machines the pieces have landed.
            long touched = IntStream.range(0, pieces).map(p -> machine("final#" + p)).distinct().count();
            int top = Arrays.stream(load).max().orElseThrow();
            System.out.printf("%3d pieces: fullest machine %5d writes %s reading the channel asks %d keys on %d machines%n",
                    pieces, top, top > LIMIT ? "too much" : "fine    ", pieces, touched);
        }
    }
}
