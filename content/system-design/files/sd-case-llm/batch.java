// 8.12 Design an LLM gateway and the path to the GPU
// Program "batch" in Java, from the Brainy Bytes System Design subject.
// Run it with java batch.java (Java 21 or newer).

// Six requests, a machine with three places. Each request needs as many steps as its answer has words.
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    static final Map<String, Integer> NEED = new TreeMap<>(Map.of("a", 2, "b", 9, "c", 3, "d", 2, "e", 4, "f", 2));
    static final int PLACES = 3;

    record Result(Map<String, Integer> ready, int steps) {}

    static Result wholeGroups() {                             // a new group starts when everybody in the old one is ready
        var ready = new TreeMap<String, Integer>();
        var names = new ArrayList<>(NEED.keySet());
        int now = 0;
        for (int i = 0; i < names.size(); i += PLACES) {
            List<String> group = names.subList(i, Math.min(i + PLACES, names.size()));
            int longest = 0;
            for (String n : group) {
                ready.put(n, now + NEED.get(n));
                longest = Math.max(longest, NEED.get(n));
            }
            now += longest;
        }
        return new Result(ready, now);
    }

    static Result stepByStep() {                              // after each step the free places are given away again
        var ready = new TreeMap<String, Integer>();
        var line = new ArrayDeque<>(NEED.keySet());
        var busy = new TreeMap<String, Integer>();
        int now = 0;
        while (!line.isEmpty() || !busy.isEmpty()) {
            while (!line.isEmpty() && busy.size() < PLACES) {
                String n = line.poll();
                busy.put(n, NEED.get(n));
            }
            now++;
            for (String n : List.copyOf(busy.keySet())) {
                busy.put(n, busy.get(n) - 1);
                if (busy.get(n) == 0) {
                    ready.put(n, now);
                    busy.remove(n);
                }
            }
        }
        return new Result(ready, now);
    }

    static int sum(Map<String, Integer> numbers) {
        return numbers.values().stream().mapToInt(Integer::intValue).sum();
    }

    static void show(String name, Result plan) {
        long inUse = Math.round(100.0 * sum(NEED) / (plan.steps() * PLACES));
        System.out.println(name + " " + plan.ready().toString().replace("=", ": "));
        System.out.printf("  steps: %d  places in use: %d percent  average wait: %.1f%n", plan.steps(), inUse, sum(plan.ready()) / 6.0);
    }

    public static void main(String[] args) {
        show("whole_groups", wholeGroups());
        show("step_by_step", stepByStep());
    }
}
