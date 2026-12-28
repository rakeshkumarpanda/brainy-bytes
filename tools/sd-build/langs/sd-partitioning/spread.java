//@note Python reads all 16 bytes of the md5 as one large number. Here the last four bytes are enough, because they alone decide the remainder of a division by 4. A TreeSet keeps every machine once and in order.
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.TreeSet;

public class Main {
    // machine 0 below the first border, and so on
    static final List<String> DAYS = List.of("2026-12-22", "2026-12-23", "2026-12-24");

    static int machine(String text) {               // the same text gives the same number on every machine
        try {
            byte[] sum = MessageDigest.getInstance("MD5").digest(text.getBytes());
            return Integer.remainderUnsigned(ByteBuffer.wrap(sum).getInt(12), 4);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);     // every Java has MD5
        }
    }

    static int rangeOf(String key) {
        return (int) DAYS.stream().filter(day -> key.compareTo(day) >= 0).count();
    }

    static void show(String title, int[] counts) {
        System.out.printf("%-34s", title);
        Arrays.stream(counts).forEach(c -> System.out.printf(" %5d", c));
        System.out.println();
    }

    public static void main(String[] args) {
        // 9,000 orders of one busy hour, 9 to 10 o'clock on 24 December, and four machines
        List<String> orders = new ArrayList<>();
        for (int m = 0; m < 60; m++) {
            for (int s = 1; s < 60; s += 2) {
                for (int n = 0; n < 5; n++) orders.add("2026-12-24 09:%02d:%02d #%d".formatted(m, s, n));
            }
        }

        int[] byRange = new int[4], byHash = new int[4];
        for (String key : orders) {
            byRange[rangeOf(key)]++;
            byHash[machine(key)]++;
        }
        System.out.printf("%,d orders of one hour%n", orders.size());
        show("ranges of the date", byRange);
        show("hash of the whole key", byHash);

        // a report for one minute: which machines must be asked?
        List<String> minute = orders.stream().filter(key -> key.startsWith("2026-12-24 09:30")).toList();
        System.out.println("one minute has " + minute.size() + " orders");
        System.out.println("  ranges: machines " + new TreeSet<>(minute.stream().map(Main::rangeOf).toList()));
        System.out.println("  hash:   machines " + new TreeSet<>(minute.stream().map(Main::machine).toList()));

        // both at once: the hash of the shop chooses the machine, inside it the rows are sorted by time
        int[] shops = new int[40], load = new int[4];
        for (int i = 0; i < 40; i++) shops[i] = machine("shop-" + i);
        for (int i = 0; i < orders.size(); i++) load[shops[i % 40]]++;
        show("hash of the shop, then the time", load);
        System.out.println("one minute of shop-7: machines [" + shops[7] + "]");
    }
}
