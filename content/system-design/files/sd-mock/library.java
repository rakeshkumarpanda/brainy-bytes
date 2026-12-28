// 8.16 Mock interviews and the final exam
// Program "library" in Java, from the Brainy Bytes System Design subject.
// Run it with java library.java (Java 21 or newer).

// The core of the library task: copies, loans and a fair line of waiting readers.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static class Title {
        int free;                                                        // copies on the shelf
        final Map<String, Integer> loans = new HashMap<>();              // reader -> last day
        final List<String> line = new ArrayList<>();                     // readers who wait
        final Map<String, Integer> kept = new LinkedHashMap<>();         // reader -> last day to fetch the copy that was laid aside

        Title(int free) {
            this.free = free;
        }
    }

    static class Library {
        private final Map<String, Title> titles = new HashMap<>();
        private final int days, hold;

        Library(Map<String, Integer> copies, int days, int hold) {
            for (var entry : copies.entrySet()) titles.put(entry.getKey(), new Title(entry.getValue()));
            this.days = days;
            this.hold = hold;
        }

        String borrow(String who, String title, int today) {
            var t = titles.get(title);
            if (t == null) return "no";
            expire(t, today);
            if (t.loans.containsKey(who)) return "no";
            if (t.kept.containsKey(who)) {                               // a copy was laid aside for this reader
                t.kept.remove(who);
            } else if (t.free > 0) {
                t.free--;
            } else {
                if (!t.line.contains(who)) t.line.add(who);
                return "place " + (t.line.indexOf(who) + 1) + " in line";
            }
            t.loans.put(who, today + days);
            return "until day " + (today + days);
        }

        String giveBack(String who, String title, int today) {
            var t = titles.get(title);
            if (t == null || t.loans.remove(who) == null) return "no";
            passOn(t, today);
            return "thanks";
        }

        private void passOn(Title t, int today) {                        // the next in line, or the shelf
            if (t.line.isEmpty()) t.free++;
            else t.kept.put(t.line.removeFirst(), today + hold);
        }

        private void expire(Title t, int today) {                        // laid aside and not fetched in time
            for (String who : List.copyOf(t.kept.keySet())) {
                if (t.kept.get(who) >= today) continue;
                t.kept.remove(who);
                passOn(t, today);
            }
        }

        int copies(String title) {                                       // always true: this number never changes
            var t = titles.get(title);
            return t.free + t.loans.size() + t.kept.size();
        }
    }

    record Step(String act, String who, int day) {}

    public static void main(String[] args) {
        var lib = new Library(Map.of("Momo", 1), 14, 3);
        for (var s : List.of(new Step("borrow", "Ada", 1), new Step("borrow", "Ben", 2), new Step("borrow", "Cem", 3),
                new Step("give_back", "Ada", 9), new Step("borrow", "Dia", 10), new Step("borrow", "Cem", 13),
                new Step("give_back", "Ben", 14), new Step("borrow", "Ben", 14))) {
            String answer = s.act().equals("borrow") ? lib.borrow(s.who(), "Momo", s.day()) : lib.giveBack(s.who(), "Momo", s.day());
            System.out.printf("day %2d %s %-9s %-16s copies %d%n", s.day(), s.who(), s.act(), answer, lib.copies("Momo"));
        }
    }
}
