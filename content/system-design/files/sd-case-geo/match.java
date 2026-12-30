// 8.5 Design nearby search and ride hailing
// Program "match" in Java, from the Brainy Bytes System Design subject.
// Run it with java match.java (Java 21 or newer).

// Three riders, three drivers, and the minutes each driver would need. Greedy against the best plan.
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class Main {
    static final List<String> riders = List.of("Asha", "Bela", "Chen");
    static final int[][] minutes = {{2, 3, 9}, {1, 8, 12}, {4, 5, 6}};      // one row for each rider, to drivers 0, 1 and 2

    static int sum(List<Integer> list) {
        return list.stream().mapToInt(Integer::intValue).sum();
    }

    /** Every way to give the free drivers to the riders from number rider on, as lists of minutes. */
    static List<List<Integer>> plans(int rider, List<Integer> free) {
        if (rider == riders.size()) return List.of(List.of());
        List<List<Integer>> all = new ArrayList<>();
        for (Integer driver : free) {
            List<Integer> others = new ArrayList<>(free);
            others.remove(driver);
            for (List<Integer> rest : plans(rider + 1, others)) {
                List<Integer> plan = new ArrayList<>(List.of(minutes[rider][driver]));
                plan.addAll(rest);
                all.add(plan);
            }
        }
        return all;
    }

    public static void main(String[] args) {
        List<Integer> free = new ArrayList<>(List.of(0, 1, 2)), greedy = new ArrayList<>();
        for (int[] row : minutes) {                                         // each request is served at once
            Integer best = free.get(0);
            for (Integer driver : free) {
                if (row[driver] < row[best]) best = driver;
            }
            free.remove(best);
            greedy.add(row[best]);
        }
        System.out.println("one after the other: " + greedy + " sum " + sum(greedy) + " longest " + Collections.max(greedy));

        List<List<Integer>> plans = plans(0, List.of(0, 1, 2));
        List<Integer> best = plans.get(0);                                  // look at all together
        for (List<Integer> plan : plans) {
            if (sum(plan) < sum(best)) best = plan;
        }
        System.out.println("all together:        " + best + " sum " + sum(best) + " longest " + Collections.max(best));
        System.out.println("plans compared: " + plans.size());
    }
}
