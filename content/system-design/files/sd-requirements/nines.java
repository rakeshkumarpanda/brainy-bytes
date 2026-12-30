// 1.4 Requirements, availability and scalability
// Program "nines" in Java, from the Brainy Bytes System Design subject.
// Run it with java nines.java (Java 21 or newer).

// How much downtime does each availability target allow?
public class Main {
    static final int DAY = 86_400;

    static String pretty(double seconds) {
        if (seconds >= 86_400) return String.format("%.1f days", seconds / 86_400);
        if (seconds >= 3_600) return String.format("%.1f hours", seconds / 3_600);
        if (seconds >= 60) return String.format("%.1f minutes", seconds / 60);
        return String.format("%.1f seconds", seconds);
    }

    public static void main(String[] args) {
        int requestsADay = 2_500_000;
        System.out.println("target    per year      per 30 days    failed requests a day");
        for (double percent : new double[] {99.0, 99.9, 99.99, 99.999}) {
            double bad = 1 - percent / 100;                     // the share that may fail
            String year = pretty(bad * 365 * DAY), month = pretty(bad * 30 * DAY);
            System.out.printf("%-7s   %-12s  %-13s  %,.0f%n", percent, year, month, bad * requestsADay);
        }
    }
}
