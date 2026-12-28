// 7.5 Several regions and disaster recovery
// Program "cells" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java cells.java (Java 21 or newer).

// A bad release and a poisonous customer, with one big system and with ten cells.
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import java.util.List;
import java.util.stream.IntStream;

public class Main {
    static int cellOf(String name, int cells) throws NoSuchAlgorithmException {
        byte[] hash = MessageDigest.getInstance("SHA-256").digest(name.getBytes(StandardCharsets.UTF_8));
        return new BigInteger(1, hash).mod(BigInteger.valueOf(cells)).intValue();
    }

    public static void main(String[] args) throws NoSuchAlgorithmException {
        List<String> customers = IntStream.rangeClosed(1, 5000).mapToObj(i -> "shop-" + i).toList();
        for (int cells : new int[] {1, 10, 50}) {
            int[] size = new int[cells];
            for (String name : customers) size[cellOf(name, cells)]++;
            int hit = size[cellOf("shop-777", cells)];
            var counts = Arrays.stream(size).summaryStatistics();
            System.out.printf("%2d cells: smallest %4d, largest %4d customers%n", cells, counts.getMin(), counts.getMax());
            System.out.printf("          shop-777 is poisonous and takes down %4d of 5000 = %.1f%%%n", hit, 100.0 * hit / 5000);
        }
    }
}
