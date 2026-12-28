// 6.8 Monolith to microservices and back
// Program "translate" in Java, from the Brainy Bytes System Design subject.
// Run it with java translate.java (Java 21 or newer).

// Two contexts use the same word, and an old system has words of its own. One place translates.
import java.util.List;
import java.util.Map;

public class Main {
    // what the shipping context calls a customer
    record Recipient(String name, String street, boolean needsRamp) {}

    // what the payment context calls a customer
    record Payer(String account, boolean trusted) {}

    // one row of the old system, exactly as it arrives
    record Row(String NM1, String NM2, String STR, String FLG, String KTO, int MAHN) {}

    static final Map<String, Row> OLD = Map.of(
        "K1", new Row("RAO", "Priya", "Hill Road 4", "RX", "77-1", 0),
        "K2", new Row("LEE", "Min", "Lake View 9", "", "77-2", 3));

    /** The only place that knows the words of the old system. */
    static class OldCustomers {
        Recipient recipient(String key) {
            var r = OLD.get(key);
            return new Recipient(r.NM2() + " " + title(r.NM1()), r.STR(), r.FLG().contains("R"));
        }

        Payer payer(String key) {
            var r = OLD.get(key);
            return new Payer(r.KTO(), r.MAHN() < 2);
        }

        private static String title(String word) {
            return word.substring(0, 1) + word.substring(1).toLowerCase();
        }
    }

    public static void main(String[] args) {
        var door = new OldCustomers();
        for (String key : List.of("K1", "K2")) {
            System.out.println(door.recipient(key));
            System.out.println("   " + door.payer(key));
        }
    }
}
