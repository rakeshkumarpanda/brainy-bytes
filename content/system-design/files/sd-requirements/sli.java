// 1.4 Requirements, availability and scalability
// Program "sli" in Java, from the Brainy Bytes System Design subject.
// Run it with java sli.java (Java 21 or newer).

// One week of a checkout service. For each day: all requests, failed requests, and answers slower than 300 ms.
public class Main {
    record Day(String name, int requests, int failed, int slow) {}

    public static void main(String[] args) {
        Day[] week = {
            new Day("Mon", 1_000_000, 180, 120), new Day("Tue", 1_000_000, 150, 100), new Day("Wed", 1_000_000, 210, 190),
            new Day("Thu", 1_000_000, 2_600, 500), new Day("Fri", 1_000_000, 200, 150), new Day("Sat", 1_000_000, 110, 90),
            new Day("Sun", 1_000_000, 170, 130)};
        double slo = 0.999;                                     // 99.9 percent of requests must be good

        int total = 0;
        for (Day day : week) total += day.requests();
        double budget = total * (1 - slo);                      // bad requests we may have in this week
        System.out.printf("budget for the week: %,.0f bad requests out of %,d%n", budget, total);
        int used = 0;
        for (Day day : week) {
            int bad = day.failed() + day.slow();
            used += bad;
            double sli = 1 - (double) bad / day.requests();
            System.out.printf("%s  SLI %.3f%%   used %4.1f%% today, %5.1f%% so far%n", day.name(), sli * 100, bad / budget * 100, used / budget * 100);
        }
        System.out.printf("SLI of the week %.3f%%, budget left %,.0f requests%n", (1 - (double) used / total) * 100, budget - used);
    }
}
