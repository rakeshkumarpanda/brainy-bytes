// 8.13 Object oriented design and patterns
// Program "open" in Java, from the Brainy Bytes System Design subject.
// Run it with java open.java (Java 21 or newer).

// Prices by kind of guest. A new kind is a new class and one more entry, and total() is never opened again.
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    interface PriceRule {
        int price(int cents);
    }

    static class FullPrice implements PriceRule {
        public int price(int cents) { return cents; }
    }

    static class StudentPrice implements PriceRule {
        public int price(int cents) { return cents * 70 / 100; }
    }

    static class StaffPrice implements PriceRule {
        public int price(int cents) { return Math.max(0, cents - 200); }
    }

    static final Map<String, PriceRule> RULES = new HashMap<>(Map.of(
            "guest", new FullPrice(), "student", new StudentPrice(), "staff", new StaffPrice()));

    static int total(String kind, List<Integer> dishes) {
        PriceRule rule = RULES.get(kind);
        int sum = 0;
        for (int cents : dishes) sum += rule.price(cents);
        return sum;
    }

    static class HappyHour implements PriceRule {         // added on Friday, in a new file
        public int price(int cents) { return cents / 2; }
    }

    public static void main(String[] args) {
        List<Integer> lunch = List.of(650, 250);
        for (String kind : List.of("guest", "student", "staff")) {
            System.out.printf("%-8s%5d%n", kind, total(kind, lunch));
        }

        RULES.put("happy", new HappyHour());
        System.out.printf("%-8s%5d%n", "happy", total("happy", lunch));
    }
}
