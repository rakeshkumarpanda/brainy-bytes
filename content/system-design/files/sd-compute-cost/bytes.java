// 7.7 Compute, autoscaling and cost
// Program "bytes" in Java, from the Brainy Bytes System Design subject.
// Run it with java bytes.java (Java 21 or newer).

// What one answer costs on its way, before and after packing it.
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import java.util.zip.GZIPOutputStream;

public class Main {
    static final int PER_MONTH = 50_000_000;                              // answers per month
    static final double OUT = 0.09, NAT = 0.045, ZONES = 0.02;            // dollars per GB, AWS N. Virginia, 25 December 2026

    /** Sixty orders as JSON. The pattern gets the number and the sum of an order. */
    static byte[] orders(String pattern) {
        return IntStream.range(0, 60).mapToObj(i -> pattern.formatted(100000 + i, 1999 + i * 7))
                .collect(Collectors.joining(", ", "[", "]")).getBytes();
    }

    static int gzip(byte[] text) throws IOException {
        var packed = new ByteArrayOutputStream();
        try (var gzip = new GZIPOutputStream(packed)) {
            gzip.write(text);
        }
        return packed.size();
    }

    public static void main(String[] args) throws IOException {
        byte[] plain = orders("""
                {"order_id": %d, "status": "delivered", "city": "Pune", "total_cents": %d}""");
        byte[] small = orders("""
                {"order_id": %d, "status": "delivered"}""");              // what the list on the phone really shows

        var sizes = new LinkedHashMap<String, Integer>();
        sizes.put("everything, plain", plain.length);
        sizes.put("everything, gzip", gzip(plain));
        sizes.put("two fields, gzip", gzip(small));
        sizes.forEach((name, size) -> {
            double gb = (double) size * PER_MONTH / 1e9;
            System.out.printf("%s: about %.1f KB, %.0f GB per month, to the internet %.0f dollars%n", name, size / 1000.0, gb, gb * OUT);
        });
        double gb = (double) plain.length * PER_MONTH / 1e9;
        System.out.printf("the plain one through a NAT gateway and between two zones as well: %.0f dollars%n", gb * (OUT + NAT + ZONES));
    }
}
