// 5.1 Logs, Kafka and brokers
// Program "moved" in Java, from the Brainy Bytes System Design subject.
// Run it with java moved.java (Java 21 or newer).

// How many keys move to another partition when the number of partitions changes?
import java.util.stream.IntStream;
import java.util.zip.CRC32;

public class Main {
    static long crc32(String key) {
        CRC32 crc = new CRC32();
        crc.update(key.getBytes());
        return crc.getValue();
    }

    static long moved(long[] hashes, int old, int now) {
        long count = 0;
        for (long h : hashes) if (h % old != h % now) count++;
        return count;
    }

    public static void main(String[] args) {
        long[] hashes = IntStream.range(0, 12_000).mapToLong(n -> crc32("order-" + n)).toArray();
        for (int now : new int[] {7, 8, 12}) {
            System.out.printf("from 6 to %2d partitions: %.0f%% of the keys move%n", now, 100.0 * moved(hashes, 6, now) / hashes.length);
        }
    }
}
