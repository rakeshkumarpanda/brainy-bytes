//@note Map.merge with Math::max does the whole work of the counter: it puts the number in, or keeps the larger one if there is already a number. A record is compared by its content, so a pair of a thing and a tag can stand in a HashSet.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;

public class Main {
    static Map<String, Integer> merge(Map<String, Integer> a, Map<String, Integer> b) {   // the larger number in each place
        Map<String, Integer> all = new HashMap<>(a);
        b.forEach((device, n) -> all.merge(device, n, Math::max));
        return all;
    }

    static int sum(Map<String, Integer> counts) {
        return counts.values().stream().mapToInt(Integer::intValue).sum();
    }

    /** The items in every possible order. */
    static List<List<Integer>> permutations(List<Integer> items) {
        if (items.isEmpty()) return List.of(List.of());
        List<List<Integer>> orders = new ArrayList<>();
        for (int i = 0; i < items.size(); i++) {
            List<Integer> others = new ArrayList<>(items);
            Integer first = others.remove(i);
            for (List<Integer> rest : permutations(others)) {
                List<Integer> order = new ArrayList<>(List.of(first));
                order.addAll(rest);
                orders.add(order);
            }
        }
        return orders;
    }

    // a shopping basket: every added thing gets a tag of its own, a removal lists the tags that it has seen
    record Entry(String thing, String tag) {}

    static class Basket {
        final Set<Entry> added = new HashSet<>();
        final Set<Entry> removed = new HashSet<>();

        void add(String thing, String tag) {
            added.add(new Entry(thing, tag));
        }

        void remove(String thing) {
            for (Entry e : added) {
                if (e.thing().equals(thing)) removed.add(e);
            }
        }

        void merge(Basket other) {
            added.addAll(other.added);
            removed.addAll(other.removed);
        }

        Set<String> things() {
            Set<String> left = new TreeSet<>();          // sorted, every name once
            for (Entry e : added) {
                if (!removed.contains(e)) left.add(e.thing());
            }
            return left;
        }
    }

    public static void main(String[] args) {
        // three phones counted alone. Likes and withdrawn likes are kept apart.
        List<Map<String, Integer>> plus = List.of(Map.of("a", 5), Map.of("b", 2), Map.of("c", 4));
        List<Map<String, Integer>> minus = List.of(Map.of("a", 1), Map.of(), Map.of("c", 1));

        Set<Integer> results = new HashSet<>();
        for (List<Integer> order : permutations(List.of(0, 1, 2, 0))) {      // phone 0 even sends its state twice
            Map<String, Integer> p = Map.of(), m = Map.of();
            for (int i : order) {
                p = merge(p, plus.get(i));
                m = merge(m, minus.get(i));
            }
            results.add(sum(p) - sum(m));
        }
        System.out.println("counter, all orders give: " + results);

        Basket phone = new Basket(), laptop = new Basket();
        phone.add("milk", "p1");
        phone.add("tea", "p2");
        laptop.merge(phone);
        System.out.println("both see: " + laptop.things());
        phone.remove("milk");                            // on the phone, without a network
        laptop.add("milk", "l1");                        // at the same time on the laptop
        laptop.remove("tea");
        phone.merge(laptop);
        laptop.merge(phone);
        System.out.println("phone:  " + phone.things() + "  laptop: " + laptop.things());
        phone.remove("milk");
        laptop.merge(phone);
        System.out.println("after one more removal: " + laptop.things() + "  tags kept: " + laptop.added.size()
                + " added, " + laptop.removed.size() + " removed");
    }
}
