// 4.3 Consistency: what readers may expect
// Program "checker" in Java, from the Brainy Bytes System Design subject.
// Run it with java checker.java (Java 21 or newer).

// Is this history linearizable? Try every order that respects real time.
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

public class Main {
    record Op(String who, String kind, int value, int start, int end) {}

    /** Returns one good order of the operations, or null. */
    static List<Op> explain(List<Op> todo, int value, List<Op> order) {
        if (todo.isEmpty()) return order;
        int firstEnd = todo.stream().mapToInt(Op::end).min().getAsInt();
        for (Op op : todo) {
            if (op.start() > firstEnd) continue;                                // another one was over before this one began
            if (op.kind().equals("read") && op.value() != value) continue;      // a read must return the current value
            List<Op> rest = new ArrayList<>(todo);
            rest.remove(op);
            List<Op> longer = new ArrayList<>(order);
            longer.add(op);
            List<Op> found = explain(rest, op.value(), longer);
            if (found != null) return found;
        }
        return null;
    }

    public static void main(String[] args) {
        Map<String, List<Op>> stories = new LinkedHashMap<>();
        stories.put("one", List.of(new Op("Asha", "write", 1, 0, 6), new Op("Bilal", "read", 1, 2, 4), new Op("Chen", "read", 1, 5, 8)));
        stories.put("two", List.of(new Op("Asha", "write", 1, 0, 6), new Op("Bilal", "read", 0, 1, 5), new Op("Chen", "read", 1, 2, 4)));
        stories.put("three", List.of(new Op("Asha", "write", 1, 0, 9), new Op("Bilal", "read", 1, 2, 4), new Op("Chen", "read", 0, 5, 8)));
        stories.forEach((name, history) -> {
            List<Op> order = explain(history, 0, List.of());
            if (order == null) {
                System.out.println(name + ": NOT linearizable");
            } else {
                System.out.println(name + ": ok, " + order.stream()
                        .map(op -> op.who() + " " + op.kind() + "s " + op.value()).collect(Collectors.joining(", ")));
            }
        });
    }
}
