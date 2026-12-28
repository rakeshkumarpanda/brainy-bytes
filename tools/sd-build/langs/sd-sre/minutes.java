//@note Map.of makes a map that nobody can change. To try out another value, the small method with copies it first. Java has no default values for parameters, so show takes the number of faults every time.
// Four faults a month. Where do the minutes go, and which habit gives the most back?
import java.util.HashMap;
import java.util.Map;

public class Main {
    static final int MONTH = 30 * 24 * 60;

    static void show(String name, Map<String, Integer> stages, int faults) {
        int each = stages.values().stream().mapToInt(Integer::intValue).sum();
        int lost = faults * each;
        double available = 100 * (1 - (double) lost / MONTH);
        System.out.printf("%-34s %3d min each, %3d a month, available %.3f%%%n", name, each, lost, available);
    }

    /** A copy of the stages in which one of them takes another time. */
    static Map<String, Integer> with(Map<String, Integer> stages, String stage, int minutes) {
        var copy = new HashMap<>(stages);
        copy.put(stage, minutes);
        return copy;
    }

    public static void main(String[] args) {
        int faults = 4;
        var stages = Map.of("notice", 12, "answer", 8, "find the cause", 35, "repair", 15);     // minutes of a usual fault

        show("today", stages, faults);
        show("half as many faults", stages, 2);
        show("a good alarm", with(stages, "notice", 2), faults);
        var firstRepair = Map.of("notice", 12, "answer", 8, "take the change back", 6);
        show("undo first, search later", firstRepair, faults);
        show("both habits", with(firstRepair, "notice", 2), faults);
    }
}
