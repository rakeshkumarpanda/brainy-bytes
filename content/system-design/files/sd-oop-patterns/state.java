// 8.13 Object oriented design and patterns
// Program "state" in Java, from the Brainy Bytes System Design subject.
// Run it with java state.java (Java 21 or newer).

// An order that accepts a wish only in the right state. The table is the whole rule.
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

public class Main {
    static final Map<String, Map<String, String>> NEXT = Map.of(
            "new", Map.of("pay", "paid", "cancel", "cancelled"),
            "paid", Map.of("cook", "cooking", "cancel", "refunding"),
            "cooking", Map.of("serve", "served"),
            "refunding", Map.of("money_back", "cancelled"),
            "served", Map.of(),
            "cancelled", Map.of());

    static class Order {
        private String state = "new";
        final List<String> story = new ArrayList<>(List.of("new"));

        boolean can(String wish) {
            return NEXT.get(state).containsKey(wish);
        }

        boolean wish(String wish) {
            if (!can(wish)) return false;
            state = NEXT.get(state).get(wish);
            story.add(state);
            return true;
        }
    }

    public static void main(String[] args) {
        for (String wishes : List.of("pay cook cancel serve", "pay cancel cook money_back", "cook pay pay")) {
            var order = new Order();
            List<String> answers = new ArrayList<>();
            for (String w : wishes.split(" ")) answers.add(order.wish(w) ? "yes" : "no");
            System.out.printf("%-28s%-16s%s%n", wishes, String.join(" ", answers), String.join(" > ", order.story));
        }
        System.out.println("a paid order can: " + new TreeSet<>(NEXT.get("paid").keySet()));
    }
}
