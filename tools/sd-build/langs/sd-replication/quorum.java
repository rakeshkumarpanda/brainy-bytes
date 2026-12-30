//@note Python has combinations ready in itertools. Here it is a short method that calls itself. The question wrote::contains is put to every member of the other group, and noneMatch is true if the answer is always no.
// Every possible group of writers against every possible group of readers. How many pairs have no member in common?
import java.util.ArrayList;
import java.util.List;

public class Main {
    record Count(int apart, int total) {}

    /** All groups of this size from the numbers from, from + 1, ... n - 1. */
    static List<List<Integer>> combinations(int from, int n, int size) {
        if (size == 0) return List.of(List.of());
        List<List<Integer>> groups = new ArrayList<>();
        for (int first = from; first < n; first++) {
            for (List<Integer> rest : combinations(first + 1, n, size - 1)) {
                List<Integer> group = new ArrayList<>(List.of(first));
                group.addAll(rest);
                groups.add(group);
            }
        }
        return groups;
    }

    /** How many pairs of a write group and a read group have no member in common? */
    static Count groups(int n, int w, int r) {
        int apart = 0, total = 0;
        for (List<Integer> wrote : combinations(0, n, w)) {
            for (List<Integer> asked : combinations(0, n, r)) {
                total++;
                if (asked.stream().noneMatch(wrote::contains)) apart++;
            }
        }
        return new Count(apart, total);
    }

    public static void main(String[] args) {
        System.out.println(" N W R   pairs without a common copy   down copies that writing / reading survives");
        int[][] plans = {{3, 1, 1}, {3, 2, 1}, {3, 2, 2}, {3, 3, 1}, {5, 3, 2}, {5, 3, 3}};
        for (int[] plan : plans) {
            int n = plan[0], w = plan[1], r = plan[2];
            Count c = groups(n, w, r);
            System.out.printf(" %d %d %d   %3d of %3d = %3.0f%%                %d / %d%n",
                    n, w, r, c.apart(), c.total(), 100.0 * c.apart() / c.total(), n - w, n - r);
        }

        // a majority read when the write reached only one copy before the writer crashed
        System.out.println();
        int[] versions = {2, 1, 1};
        for (List<Integer> asked : combinations(0, 3, 2)) {
            List<Integer> names = asked.stream().map(i -> i + 1).toList();
            int newest = asked.stream().mapToInt(i -> versions[i]).max().orElseThrow();
            System.out.println("asked copies " + names + " -> version " + newest);
        }
    }
}
