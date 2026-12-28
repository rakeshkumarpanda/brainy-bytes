//@note The text speaks of a line with minus signs that divides and rounds up. In Java this is Math.ceil.
//@varies The mean is exactly 83.25. Python rounds this to the even digit and prints 83.2, and Java rounds up and prints 83.3.
// Twenty response times in ms from one minute of a service. Compare the mean with the percentiles.
import java.util.Arrays;

public class Main {
    static int percentile(int[] values, int p) {
        // nearest rank: the smallest value that at least p percent of the values are at or below
        int[] ordered = values.clone();
        Arrays.sort(ordered);
        int rank = Math.max(1, (int) Math.ceil(p * ordered.length / 100.0));
        return ordered[rank - 1];
    }

    public static void main(String[] args) {
        int[] times = {12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950};

        double mean = (double) Arrays.stream(times).sum() / times.length;
        System.out.printf("mean %.1f ms%n", mean);
        for (int p : new int[] {50, 90, 95, 99}) {
            System.out.printf("p%-3d %d ms%n", p, percentile(times, p));
        }
        System.out.println("2 of 20 requests were slow, and the mean hides them: it is neither typical nor worst");
    }
}
