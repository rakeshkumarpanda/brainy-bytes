// 3.1 Database basics for design
// Program "orders_of_events" in Java, from the Brainy Bytes System Design subject.
// Run it with java orders_of_events.java (Java 21 or newer).

// Two buyers, each with two steps: read the number of seats, then write the number minus one.
// We try every possible order of the four steps and look at what is left of 10 seats.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static List<List<String>> permutations(List<String> steps) {
        if (steps.isEmpty()) return List.of(List.of());
        List<List<String>> all = new ArrayList<>();
        for (String first : steps) {
            List<String> rest = new ArrayList<>(steps);
            rest.remove(first);
            for (List<String> tail : permutations(rest)) {
                List<String> order = new ArrayList<>();
                order.add(first);
                order.addAll(tail);
                all.add(order);
            }
        }
        return all;
    }

    public static void main(String[] args) {
        int good = 0, bad = 0;
        for (List<String> order : permutations(List.of("A reads", "A writes", "B reads", "B writes"))) {
            if (order.indexOf("A reads") > order.indexOf("A writes") || order.indexOf("B reads") > order.indexOf("B writes")) {
                continue;                              // a buyer always reads before writing
            }
            int seats = 10;
            Map<String, Integer> seen = new HashMap<>();
            for (String step : order) {
                String who = step.split(" ")[0], what = step.split(" ")[1];
                if (what.equals("reads")) seen.put(who, seats);
                else seats = seen.get(who) - 1;
            }
            if (seats == 8) good++;
            else bad++;
            System.out.println(String.join(", ", order) + " -> " + seats + " left " + (seats == 8 ? "" : "(wrong)"));
        }
        System.out.println("right: " + good + "  wrong: " + bad);
    }
}
