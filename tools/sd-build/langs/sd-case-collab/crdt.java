//@note The name of a letter is a record. Two records with equal content are equal, so they work as keys of a HashMap. putAll and addAll are the whole merge, because a map and a set keep everything once.
// Letters with names. To merge two copies means to put their letters together.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;

public class Main {
    record Name(int clock, String who) {}                       // number and person
    record Letter(Name after, char ch) {}
    record Part(Map<Name, Letter> letters, Set<Name> deleted) {}

    static final Name START = new Name(0, "");
    static final Comparator<Name> NEWEST_FIRST = Comparator.comparingInt(Name::clock).thenComparing(Name::who).reversed();

    static String show(Map<Name, Letter> letters, Set<Name> deleted) {
        StringBuilder out = new StringBuilder();
        walk(START, letters, deleted, out);
        return out.toString();
    }

    static void walk(Name name, Map<Name, Letter> letters, Set<Name> deleted, StringBuilder out) {
        if (!name.equals(START) && !deleted.contains(name)) out.append(letters.get(name).ch());
        letters.keySet().stream()
                .filter(n -> letters.get(n).after().equals(name))
                .sorted(NEWEST_FIRST)
                .forEach(child -> walk(child, letters, deleted, out));
    }

    static Map<Name, Letter> typed(String who, int clock, Name after, String word) {
        Map<Name, Letter> letters = new HashMap<>();
        for (char ch : word.toCharArray()) {
            Name name = new Name(++clock, who);
            letters.put(name, new Letter(after, ch));
            after = name;
        }
        return letters;
    }

    static Part merge(List<Part> parts) {
        Part all = new Part(new HashMap<>(), new HashSet<>());
        for (Part part : parts) {
            all.letters().putAll(part.letters());
            all.deleted().addAll(part.deleted());
        }
        return all;
    }

    static List<List<Part>> permutations(List<Part> items) {
        if (items.isEmpty()) return List.of(List.of());
        List<List<Part>> orders = new ArrayList<>();
        for (int i = 0; i < items.size(); i++) {
            List<Part> others = new ArrayList<>(items);
            Part first = others.remove(i);
            for (List<Part> rest : permutations(others)) {
                List<Part> order = new ArrayList<>(List.of(first));
                order.addAll(rest);
                orders.add(order);
            }
        }
        return orders;
    }

    public static void main(String[] args) {
        Name i = new Name(2, "asha");
        Part base = new Part(typed("asha", 0, START, "Hi you"), Set.of());          // names (1, asha) to (6, asha)
        Part asha = new Part(typed("asha", 6, i, " dear"), Set.of());               // after the i, offline
        Part ben = new Part(typed("ben", 6, i, ", all"), Set.of());
        Part gone = new Part(Map.of(), Set.of(new Name(4, "asha"), new Name(5, "asha"), new Name(6, "asha")));     // Ben also deletes "you"
        System.out.println("asha sees  " + show(merge(List.of(base, asha)).letters(), Set.of()));
        System.out.println("ben sees   " + show(merge(List.of(base, ben)).letters(), gone.deleted()));

        List<Part> parts = List.of(base, asha, ben, gone, asha);                    // the last one comes twice
        Set<String> results = new TreeSet<>();
        for (List<Part> order : permutations(parts)) {
            Part all = merge(order);
            results.add(show(all.letters(), all.deleted()));
        }
        Part all = merge(parts);
        System.out.println("all 120 orders of arrival give: " + results);
        System.out.println("letters kept for " + show(all.letters(), all.deleted()).length() + " visible ones: " + all.letters().size());
    }
}
