//@note The hash comes from the class MessageDigest. It is far too large for a long, so it becomes a BigInteger before the remainder is taken.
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
        //@ A hash turns the name into a large number that is always the same for this name.
        byte[] hash = MessageDigest.getInstance("SHA-256").digest(name.getBytes(StandardCharsets.UTF_8));
        //@ The rest of the division by the number of cells is the number of the cell.
        return new BigInteger(1, hash).mod(BigInteger.valueOf(cells)).intValue();
    }

    public static void main(String[] args) throws NoSuchAlgorithmException {
        //@ Five thousand customers with a name each.
        List<String> customers = IntStream.rangeClosed(1, 5000).mapToObj(i -> "shop-" + i).toList();
        for (int cells : new int[] {1, 10, 50}) {
            int[] size = new int[cells];
            //@ We count how many customers each cell gets.
            for (String name : customers) size[cellOf(name, cells)]++;
            int hit = size[cellOf("shop-777", cells)];
            var counts = Arrays.stream(size).summaryStatistics();
            System.out.printf("%2d cells: smallest %4d, largest %4d customers%n", cells, counts.getMin(), counts.getMax());
            System.out.printf("          shop-777 is poisonous and takes down %4d of 5000 = %.1f%%%n", hit, 100.0 * hit / 5000);
        }
    }
}
