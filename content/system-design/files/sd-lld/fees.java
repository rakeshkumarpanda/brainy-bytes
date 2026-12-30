// 8.14 The low level design round
// Program "fees" in Java, from the Brainy Bytes System Design subject.
// Run it with java fees.java (Java 21 or newer).

// The interviewer changes his mind three times. The lot is never opened, only the fee is put together anew.
import java.util.LinkedHashMap;
import java.util.Map;

public class Main {
    interface Fee {
        int cents(int minutes);
    }

    static class HourlyFee implements Fee {
        public int cents(int minutes) {
            int m = Math.max(minutes, 1), days = m / 1440, hours = (m % 1440 + 59) / 60;
            return days * 2000 + (hours == 0 ? 0 : Math.min(2000, 300 + 200 * (hours - 1)));
        }
    }

    record FreeStart(Fee inner, int minutes) implements Fee {       // "the first ten minutes should be free"
        public int cents(int parked) { return parked <= minutes ? 0 : inner.cents(parked); }
    }

    record Resident(Fee inner) implements Fee {                     // "people who live here pay half"
        public int cents(int minutes) { return inner.cents(minutes) / 2; }
    }

    record AtMost(Fee inner, int limit) implements Fee {            // "but on Sundays never more than 4.00"
        public int cents(int minutes) { return Math.min(limit, inner.cents(minutes)); }
    }

    public static void main(String[] args) {
        Fee plain = new HourlyFee();
        Map<String, Fee> rules = new LinkedHashMap<>();
        rules.put("plain", plain);
        rules.put("free start", new FreeStart(plain, 10));
        rules.put("resident", new Resident(new FreeStart(plain, 10)));
        rules.put("resident Sunday", new AtMost(new Resident(new FreeStart(plain, 10)), 400));

        int[] stays = {8, 60, 61, 300};
        System.out.printf("%-16s", "minutes");
        for (int m : stays) System.out.printf(" %5d", m);
        System.out.println();
        for (var rule : rules.entrySet()) {
            System.out.printf("%-16s", rule.getKey());
            for (int m : stays) System.out.printf(" %5d", rule.getValue().cents(m));
            System.out.println();
        }
    }
}
