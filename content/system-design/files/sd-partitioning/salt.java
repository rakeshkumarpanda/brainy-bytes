// 3.6 Partitioning and sharding
// Program "salt" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java salt.java (Java 21 or newer).

import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import java.util.stream.IntStream;

public class Main {
    static final int MACHINES = 8;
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
            for (int n = 0; n < 3000; n++) load[machine("final#" + n % pieces)]++;
            long touched = IntStream.range(0, pieces).map(p -> machine("final#" + p)).distinct().count();
            int top = Arrays.stream(load).max().orElseThrow();
            System.out.printf("%3d pieces: fullest machine %5d writes %s reading the channel asks %d keys on %d machines%n",
                    pieces, top, top > LIMIT ? "too much" : "fine    ", pieces, touched);
        }
    }
}
