// 4.3 Consistency: what readers may expect
// Program "cap" in Java, from the Brainy Bytes System Design subject.
// Run it with java cap.java (Java 21 or newer).

// A line between two halves is cut for 10 of 60 seconds. What do users on both sides get?
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static final int CUT_FROM = 20, CUT_TO = 30;       // the seconds of the cut
    static final int BIG = 7, SMALL = 3;               // requests per second on each side

    record Change(int second, int n) {}                // when it was made, and its number

    static String day(boolean refuse) {
        // the last change of each of 5 records, on both sides
        Map<Integer, Change> big = new HashMap<>(), small = new HashMap<>();
        int served = 0, refused = 0, n = 0, conflicts = 0;
        for (int second = 0; second < 60; second++) {
            boolean apart = CUT_FROM <= second && second < CUT_TO;
            if (second == CUT_TO) {                    // the line is back: compare and join
                for (int record = 0; record < 5; record++) {
                    Change a = big.get(record), b = small.get(record);
                    if (a.n() != b.n() && a.second() >= CUT_FROM && b.second() >= CUT_FROM) conflicts++;
                    Change newest = a.n() > b.n() ? a : b;
                    big.put(record, newest);
                    small.put(record, newest);
                }
            }
            for (int i = 0; i < BIG + SMALL; i++) {
                n++;
                int record = n % 5;
                Map<Integer, Change> side = i < BIG ? big : small;
                if (apart && refuse && side == small) {
                    refused++;                         // this side has no majority
                    continue;
                }
                served++;
                for (var copy : apart ? List.of(side) : List.of(big, small)) copy.put(record, new Change(second, n));
            }
        }
        return "served %d, refused %d, records in conflict %d".formatted(served, refused, conflicts);
    }

    public static void main(String[] args) {
        System.out.println("the minority refuses:   " + day(true));
        System.out.println("both sides go on:       " + day(false));

        System.out.println();
        System.out.println("no cut at all: how long does one write take?");
        int[] toCopy = {2, 70, 140};                   // ms there and back to each of three copies
        Arrays.sort(toCopy);
        System.out.println("  answer after the nearest copy: " + toCopy[0] + " ms");
        System.out.println("  answer after a majority:       " + toCopy[1] + " ms");
    }
}
