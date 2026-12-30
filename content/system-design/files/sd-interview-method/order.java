// 1.5 The design interview method
// Program "order" in Java, from the Brainy Bytes System Design subject.
// Run it with java order.java (Java 21 or newer).

// Scans of one parcel in the order in which they reach us. One comes twice, and one comes late.
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Scan(String eventId, String scannedAt, String text) {}

    public static void main(String[] args) {
        List<Scan> arrivals = List.of(
                new Scan("e1", "08:00", "accepted in Pune"),
                new Scan("e2", "14:10", "left Pune"),
                new Scan("e4", "19:45", "out for delivery"),
                new Scan("e4", "19:45", "out for delivery"),        // the scanner got no answer and sent it again
                new Scan("e5", "20:30", "delivered"),
                new Scan("e3", "18:20", "arrived in Mumbai"));      // this scanner had no network for two hours

        // The simple way: count every message and let the newest message win.
        int count = 0;
        String status = null;
        for (Scan scan : arrivals) {
            count++;
            status = scan.text();
        }
        System.out.println("by arrival:   " + count + " scans, status: " + status);

        // The careful way: one row per event id, and the time of the scan decides.
        Map<String, Scan> rows = new HashMap<>();
        Scan latest = null;
        for (Scan scan : arrivals) {
            if (rows.containsKey(scan.eventId())) continue;
            rows.put(scan.eventId(), scan);
            if (latest == null || scan.scannedAt().compareTo(latest.scannedAt()) > 0) latest = scan;
        }
        System.out.println("by scan time: " + rows.size() + " scans, status: " + latest.text());
    }
}
