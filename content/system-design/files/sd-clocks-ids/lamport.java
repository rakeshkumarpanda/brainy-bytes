// 4.2 Time, order and unique ids
// Program "lamport" in Java, from the Brainy Bytes System Design subject.
// Run it with java lamport.java (Java 21 or newer).

// Lamport clocks. Nobody looks at the wall. Everybody only counts.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Step(String who, String what, String letter) {}
    record Seen(int number, String who, String what) {}

    public static void main(String[] args) {
        List<Step> story = List.of(
            new Step("Asha", "writes the list", ""),
            new Step("Chen", "makes tea", ""),
            new Step("Asha", "sends the list", "list"),
            new Step("Bilal", "gets the list", "list"),
            new Step("Bilal", "goes shopping", ""),
            new Step("Chen", "washes the cups", ""),
            new Step("Bilal", "sends the bill", "bill"),
            new Step("Chen", "gets the bill", "bill"));
        Map<String, Integer> clock = new HashMap<>(), onTheWay = new HashMap<>();
        List<Seen> seen = new ArrayList<>();
        for (Step step : story) {
            int number = clock.getOrDefault(step.who(), 0);
            // receive: jump past the number on the letter
            number = Math.max(number, onTheWay.getOrDefault(step.letter(), 0));
            number++;                                        // every event counts one up
            clock.put(step.who(), number);
            if (step.what().startsWith("sends")) onTheWay.put(step.letter(), number);    // the letter carries the number
            seen.add(new Seen(number, step.who(), step.what()));
        }

        for (Seen s : seen) System.out.printf("%-6s %d  %s%n", s.who(), s.number(), s.what());
        System.out.println();
        System.out.println("one order for everybody, ties broken by name:");
        seen.sort(Comparator.comparing(Seen::number).thenComparing(Seen::who));
        System.out.println(String.join(" / ", seen.stream().map(s -> s.number() + s.who().substring(0, 1)).toList()));
    }
}
