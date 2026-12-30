// 5.4 Batch and stream processing
// Program "joins" in Java, from the Brainy Bytes System Design subject.
// Run it with java joins.java (Java 21 or newer).

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.zip.CRC32;

public class Main {
    record Sale(String shop, int rupees) {}
    record Result(int moved, int[] load) {}

    static final int MACHINES = 4;
    static final Map<String, String> shops = new HashMap<>();              // a small table, 100 rows

    static int homeOf(String key) {
        CRC32 sum = new CRC32();
        sum.update(key.getBytes());
        return (int) (sum.getValue() % MACHINES);
    }

    /** Send both tables over the network, so that equal keys meet on one machine. */
    static Result shuffleJoin(List<Sale> rows) {
        int[] load = new int[MACHINES];
        int moved = 0;
        for (int i = 0; i < rows.size(); i++) {
            int target = homeOf(rows.get(i).shop());
            if (target != i % MACHINES) moved++;                           // row i lies on machine i % 4 at the start
            load[target]++;
        }
        return new Result(moved, load);
    }

    /** Leave the large table where it is and copy the small one to every machine. */
    static Result broadcastJoin(List<Sale> rows) {
        int[] load = new int[MACHINES];
        Arrays.fill(load, rows.size() / MACHINES);
        return new Result(shops.size() * MACHINES, load);
    }

    /** Cut the hot key into pieces: s7#0, s7#1 and so on. The other table is copied for each piece. */
    static int[] saltedJoin(List<Sale> rows, String hot, int pieces) {
        int[] load = new int[MACHINES];
        for (int i = 0; i < rows.size(); i++) {
            String shop = rows.get(i).shop();
            String key = shop.equals(hot) ? shop + "#" + i % pieces : shop;
            load[homeOf(key)]++;
        }
        return load;
    }

    static String show(int[] load) {
        return "load " + Arrays.toString(load) + ", slowest " + Arrays.stream(load).max().orElse(0);
    }

    static void compare(String name, List<Sale> rows) {
        Result shuffle = shuffleJoin(rows), broadcast = broadcastJoin(rows);
        System.out.printf("%-7s shuffle:   %6d rows moved, %s%n", name, shuffle.moved(), show(shuffle.load()));
        System.out.printf("%-7s broadcast: %6d rows moved, %s%n", name, broadcast.moved(), show(broadcast.load()));
    }

    public static void main(String[] args) {
        Random random = new Random(3);
        for (int n = 0; n < 100; n++) shops.put("s" + n, "city " + n % 5);
        List<Sale> sales = new ArrayList<>(), skewed = new ArrayList<>();
        for (int n = 0; n < 20_000; n++) sales.add(new Sale("s" + random.nextInt(100), 10));     // a large one
        for (Sale sale : sales) skewed.add(random.nextBoolean() ? new Sale("s7", 10) : sale);    // half of all sales in one shop

        compare("even", sales);
        compare("skewed", skewed);
        System.out.println("skewed  salted:                       " + show(saltedJoin(skewed, "s7", 8)));
    }
}
