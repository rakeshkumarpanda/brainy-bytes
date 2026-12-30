// 8.2 News feed and notifications
// Program "estimate" in Java, from the Brainy Bytes System Design subject.
// Run it with java estimate.java (Java 21 or newer).

// The feed in numbers: is it cheaper to deliver every post or to collect at every reading?
public class Main {
    static void line(String name, double perSecond) {
        System.out.printf("%-17s %,12.0f per second, %,12.0f in the busy hour%n", name, perSecond, perSecond * 5);
    }

    public static void main(String[] args) {
        double people = 100_000_000;                // open the app on a normal day
        int opens = 10;                             // feeds opened by each of them per day
        double posts = 20_000_000;                  // new posts per day
        int followers = 200, follows = 200;         // on average
        final int DAY = 86_400;

        double reads = people * opens / DAY;
        double writes = posts / DAY;
        double deliver = writes * followers;
        double collect = reads * follows;
        line("feeds opened", reads);
        line("new posts", writes);
        line("deliver: writes", deliver);
        line("collect: looks", collect);
        System.out.printf("collecting is %.0f times as much work%n", collect / deliver);
        System.out.printf("stored feeds      %.2f TB for 800 entries of 16 bytes each%n", people * 800 * 16 / 1e12);
    }
}
