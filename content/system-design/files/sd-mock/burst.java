// 8.16 Mock interviews and the final exam
// Program "burst" in Java, from the Brainy Bytes System Design subject.
// Run it with java burst.java (Java 21 or newer).

// The last hour before the deadline, minute by minute. Uploads go to file storage, the check of each file waits in a line.
public class Main {
    static final int CHECKED = 100 * 60 / 2;                             // 100 workers, 2 seconds for each file

    /** 110,000 of 200,000 students come in the last hour. */
    static int arrive(int minute) {
        return minute < 50 ? 1_000 : minute < 59 ? 4_444 : minute == 59 ? 20_004 : 0;
    }

    public static void main(String[] args) {
        int waiting = 0, longest = 0, minute = 0, all = 0, busiest = 0;
        while (minute < 60 || waiting > 0) {
            int files = arrive(minute);
            all += files;
            busiest = Math.max(busiest, files);
            waiting += files;
            waiting -= Math.min(waiting, CHECKED);
            longest = Math.max(longest, waiting);
            minute++;
            if (minute == 50 || minute == 59 || minute == 60) {
                System.out.printf("minute %d: %,6d files wait for their check%n", minute, waiting);
            }
        }
        System.out.printf("handed in: %,d  busiest minute: %.0f a second%n", all, busiest / 60.0);
        System.out.println("the last check is done " + (minute - 60) + " minutes after the deadline");
        System.out.println("workers needed to check everything at once: " + Math.ceilDiv(busiest * 2, 60));
    }
}
