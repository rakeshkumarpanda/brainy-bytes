//@note The method at turns the text into minutes since midnight, and two times are subtracted like normal numbers. Java also has the type LocalTime for a clock on the wall, which larger programs use together with Duration.
// The two numbers of a recovery, worked out from the clock on the wall.
import java.util.LinkedHashMap;

public class Main {
    /** Minutes since midnight. */
    static int at(String text) {
        String[] parts = text.split(":");
        return Integer.parseInt(parts[0]) * 60 + Integer.parseInt(parts[1]);
    }

    public static void main(String[] args) {
        int lastBackup  = at("02:00");
        int disaster    = at("13:20");
        int noticed     = at("13:35");
        int decided     = at("14:10");
        int dataGb      = 720;
        int mbPerS      = 100;
        int checkingMin = 30;

        int lost = disaster - lastBackup;
        int copy = dataGb * 1000 / mbPerS / 60;
        var parts = new LinkedHashMap<String, Integer>();       // keeps the order in which the parts were added
        parts.put("until noticed", noticed - disaster);
        parts.put("until decided", decided - noticed);
        parts.put("copying", copy);
        parts.put("checking", checkingMin);

        int closed = parts.values().stream().mapToInt(Integer::intValue).sum();
        System.out.printf("work lost: %.1f hours%n", lost / 60.0);
        parts.forEach((name, minutes) -> System.out.printf("  %-14s %5d min%n", name, minutes));
        System.out.printf("closed for: %.1f hours%n", closed / 60.0);
        System.out.println("promise of 1 hour lost work kept:  " + (lost <= 60));
        System.out.println("promise of 4 hours closed kept:    " + (closed <= 240));
    }
}
