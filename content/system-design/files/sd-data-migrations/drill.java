// 7.4 Changing data while the system runs
// Program "drill" in Java, from the Brainy Bytes System Design subject.
// Run it with java drill.java (Java 21 or newer).

// Two copies of a table with 4,096 rows. Which rows differ? We compare sums of whole ranges first.
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

public class Main {
    static final Map<Integer, String> OLD = new HashMap<>();
    static final Map<Integer, String> FRESH = new HashMap<>();
    static int asked = 0;

    /** One short sum for many rows. In a database this is one question. */
    static String total(Map<Integer, String> table, int low, int high) {
        String text = IntStream.range(low, high)
                .mapToObj(n -> n + "=" + table.getOrDefault(n, "None")).collect(Collectors.joining("|"));
        try {
            byte[] sum = MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(sum).substring(0, 8);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                    // every Java has SHA-256
        }
    }

    static List<Integer> differ(int low, int high) {
        asked++;
        if (total(OLD, low, high).equals(total(FRESH, low, high))) return List.of();
        if (high - low == 1) return List.of(low);
        int middle = (low + high) / 2;
        var rows = new ArrayList<>(differ(low, middle));
        rows.addAll(differ(middle, high));
        return rows;
    }

    static String show(String value) {
        return value == null ? "null" : "\"" + value + "\"";
    }

    public static void main(String[] args) {
        for (int n = 0; n < 4096; n++) OLD.put(n, "person " + n);
        FRESH.putAll(OLD);
        FRESH.put(1500, "person 15OO");                            // letters in place of zeros
        FRESH.put(1501, "");
        FRESH.remove(4000);

        System.out.println("count of rows: " + OLD.size() + " and " + FRESH.size());
        System.out.println("all in one sum: " + total(OLD, 0, 4096) + " and " + total(FRESH, 0, 4096));
        var rows = differ(0, 4096);
        System.out.println("different rows: " + rows);
        System.out.println("sums compared : " + asked + " instead of " + OLD.size() + " rows sent over the network");
        for (int n : rows) System.out.println("  " + n + ": " + show(OLD.get(n)) + " and " + show(FRESH.get(n)));
    }
}
