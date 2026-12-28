//@varies The random numbers of Java are others than those of Python, so the counts differ a little and the conclusion is the same.
// Three copies, W = 2, R = 2. Quorums overlap, and still a later reader can see an older value.
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.TreeMap;
import java.util.stream.Collectors;

public class Main {
    record Read(Set<Integer> asked, int value) {}

    static Read read(int[] arrives, int at, Set<Integer> repaired, Random random) {
        //@ To ask two of three copies is the same as to leave one out.
        int leftOut = random.nextInt(3);
        Set<Integer> asked = Set.of((leftOut + 1) % 3, (leftOut + 2) % 3);
        int value = 0;
        for (int c : asked) {
            if (arrives[c] <= at || repaired.contains(c)) value = 1;
        }
        return new Read(asked, value);
    }

    /** The writer sends version 1 to all copies, and the messages arrive one by one. A reads, and then B reads. */
    static String trial(boolean repair, Random random) {
        int[] arrives = new int[3];
        for (int c = 0; c < 3; c++) arrives[c] = random.nextInt(1, 101);      // 1 to 100 ms
        int start = random.nextInt(1, 101);
        Read a = read(arrives, start, Set.of(), random);
        Set<Integer> fixed = repair && a.value() == 1 ? a.asked() : Set.of(); // A writes the newest value back before it answers
        Read b = read(arrives, start + 5, fixed, random);
        return "A " + a.value() + " then B " + b.value();
    }

    public static void main(String[] args) {
        for (boolean repair : new boolean[] {false, true}) {
            Random random = new Random(1);
            Map<String, Integer> seen = new TreeMap<>();
            for (int i = 0; i < 20_000; i++) seen.merge(trial(repair, random), 1, Integer::sum);
            System.out.println((repair ? "with repair: " : "plain quorum: ") + seen.entrySet().stream()
                    .map(e -> e.getKey() + ": " + e.getValue()).collect(Collectors.joining(", ")));
        }
    }
}
