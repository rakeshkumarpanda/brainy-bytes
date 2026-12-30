// 7.3 Changing code and settings safely
// Program "waves" in Java, from the Brainy Bytes System Design subject.
// Run it with java waves.java (Java 21 or newer).

// A release walks through 24 cells. How many people meet a fault that shows itself only after some hours?
import java.util.List;

public class Main {
    static final int CELLS = 24;

    record Plan(String name, List<Integer> waves, int firstBake, int bake) {
        /** Says how many cells were reached and after how many hours, until we stop or until the journey is over. */
        Walk walk(int showsAfter) {
            int clock = 0, reached = 0;
            for (int i = 0; i < waves.size(); i++) {
                reached += waves.get(i);
                int wait = i == 0 ? firstBake : bake;
                if (clock + wait >= showsAfter) {               // the first cell has been running since hour 0
                    return new Walk(reached, showsAfter);
                }
                clock += wait;
            }
            return new Walk(reached, clock);
        }
    }

    record Walk(int reached, int hours) {}

    public static void main(String[] args) {
        var steps = List.of(1, 1, 2, 4, 8, 8);
        var plans = List.of(new Plan("all cells at once     ", List.of(24), 0, 0),
                new Plan("waves, 1 h between    ", steps, 1, 1),
                new Plan("waves, 12 h then 4 h  ", steps, 12, 4));
        System.out.println("plan                    journey   fault shows after:  1 h      6 h      20 h");
        for (var plan : plans) {
            int journey = plan.walk(Integer.MAX_VALUE).hours();
            System.out.printf("%s  %4d h                      %3d/%d   %3d/%d   %3d/%d%n", plan.name(), journey,
                    plan.walk(1).reached(), CELLS, plan.walk(6).reached(), CELLS, plan.walk(20).reached(), CELLS);
        }
    }
}
