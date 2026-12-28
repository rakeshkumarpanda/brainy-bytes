// 8.7 Design payments, a wallet and a stock exchange
// Program "recon" in Java, from the Brainy Bytes System Design subject.
// Run it with java recon.java (Java 21 or newer).

// In the evening we compare our own book with the file of the bank, line by line.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

public class Main {
    record Line(String ref, int amount) {}

    static String difference(Integer mine, List<Integer> theirs) {
        if (mine == null) return "the bank has it, we do not";
        if (theirs.isEmpty()) return "we have it, the bank does not";
        if (theirs.size() > 1) return "charged more than once";
        return "different amount";
    }

    public static void main(String[] args) {
        Map<String, Integer> ours = Map.of("p1", 45000, "p2", 12000, "p3", 8000, "p4", 30000, "p5", 2500);   // payment -> paise
        List<Line> bank = List.of(new Line("p1", 45000), new Line("p2", 12000), new Line("p4", 3000),
                new Line("p5", 2500), new Line("p5", 2500), new Line("p9", 7000));

        Map<String, List<Integer>> seen = new HashMap<>();
        for (Line line : bank) seen.computeIfAbsent(line.ref(), ref -> new ArrayList<>()).add(line.amount());

        var refs = new TreeSet<>(ours.keySet());             // a TreeSet is always sorted
        refs.addAll(seen.keySet());
        for (String ref : refs) {
            Integer mine = ours.get(ref);
            List<Integer> theirs = seen.getOrDefault(ref, List.of());
            if (mine != null && theirs.equals(List.of(mine))) continue;   // the normal case, nothing to do
            System.out.println(ref + ": ours " + mine + ", bank " + theirs + ": " + difference(mine, theirs));
        }

        int ourTotal = ours.values().stream().mapToInt(Integer::intValue).sum();
        int bankTotal = bank.stream().mapToInt(Line::amount).sum();
        System.out.println("our total " + ourTotal + "  bank total " + bankTotal);
    }
}
