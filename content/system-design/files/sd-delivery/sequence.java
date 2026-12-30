// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "sequence" in Java, from the Brainy Bytes System Design subject.
// Run it with java sequence.java (Java 21 or newer).

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    /** The leader of one partition. For each producer it remembers the last number it has taken. */
    static class Partition {
        final List<String> log = new ArrayList<>();
        final Map<String, Integer> last = new HashMap<>();

        String append(String producer, int number, String value) {
            int before = last.getOrDefault(producer, -1);
            if (number <= before) return "known, not written again";
            if (number > before + 1) return "refused, number " + (before + 1) + " is missing";
            log.add(value);
            last.put(producer, number);
            return "written at " + (log.size() - 1);
        }
    }

    public static void main(String[] args) {
        Partition p = new Partition();
        System.out.println("m0:          " + p.append("P7", 0, "m0"));
        System.out.println("m1:          " + p.append("P7", 1, "m1") + " (the answer gets lost)");
        System.out.println("m1 again:    " + p.append("P7", 1, "m1"));
        System.out.println("m3 too soon: " + p.append("P7", 3, "m3"));
        System.out.println("m2:          " + p.append("P7", 2, "m2"));
        System.out.println("m3 again:    " + p.append("P7", 3, "m3"));
        System.out.println(p.log);

        // The program is started again. It gets a new producer id and sends m3 once more.
        System.out.println("after a restart: " + p.append("P8", 0, "m3"));
        System.out.println(p.log);
    }
}
