// 8.6 Design ticket booking and flash sales
// Program "room" in Java, from the Brainy Bytes System Design subject.
// Run it with java room.java (Java 21 or newer).

// A waiting room: two million people come at the opening, and the shop can serve only some of them at a time.
public class Main {
    public static void main(String[] args) {
        int visit = 180;                                 // seconds that a visitor stays in the shop
        int people = 2_000_000, tickets = 60_000;
        double basket = 2.5, share = 0.6;                // 60 percent of those who enter really buy

        double buyers = tickets / basket;
        double letIn = buyers / share;                   // so many must enter until the tickets are gone
        for (int inside : new int[]{3_000, 9_000}) {     // how many visitors the shop can serve at the same time
            double perSecond = (double) inside / visit;  // Little's law: people inside = arrivals per second x time inside
            System.out.printf("%,d inside: %.1f enter each second, sold out after %.0f minutes%n", inside, perSecond, letIn / perSecond / 60);
        }
        System.out.printf("number %,.0f in the line is about the last one with a chance%n", letIn);
        System.out.printf("%,.0f people wait for nothing, so tell them early%n", people - letIn);
    }
}
