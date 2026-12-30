// 8.3 Chat and presence
// Program "estimate" in Java, from the Brainy Bytes System Design subject.
// Run it with java estimate.java (Java 21 or newer).

// Chat in numbers: asking all the time against keeping a line open.
public class Main {
    public static void main(String[] args) {
        double people = 100_000_000;            // write or read on a normal day
        double online = 20_000_000;             // have the app open at the same moment in the evening
        int messages = 40;                      // sent by each person per day
        final int DAY = 86_400;

        double polls = online / 2;                                  // everybody asks every 2 seconds
        double sent = people * messages / DAY * 5;                  // busy hour
        System.out.printf("questions by polling  %,12.0f per second, %,.0f app servers%n", polls, polls / 3000);
        System.out.printf("messages              %,12.0f per second in the busy hour%n", sent);
        System.out.printf("questions without any news: %.1f%%%n", 100 * (1 - sent / polls));
        System.out.printf("open lines            %,12.0f on %,.0f gateways of 100,000 lines%n", online, online / 100_000);
        System.out.printf("signs of life         %,12.0f per second, one per line every 30 seconds%n", online / 30);
        double size = people * messages * 200;
        System.out.printf("text per day          %.1f TB, per year with 3 copies %,.0f TB%n", size / 1e12, size * 365 * 3 / 1e12);
    }
}
