// 8.4 Collaborative editing and offline sync
// Program "estimate" in Java, from the Brainy Bytes System Design subject.
// Run it with java estimate.java (Java 21 or newer).

// Editing together in numbers: whole documents against small changes.
public class Main {
    public static void main(String[] args) {
        int openDocs = 2_000_000;               // open in the busy hour
        int people = 3_000_000;                 // looking at them, 1.5 for each document
        int typing = people / 10;               // really typing in this moment
        int bundles = 2;                        // each of them sends 2 bundles of keystrokes per second
        double doc = 100_000, change = 100;     // bytes

        int changes = typing * bundles;
        System.out.printf("changes            %,10d per second%n", changes);
        System.out.printf("as whole documents %,10.0f GB per second%n", changes * doc / 1e9);
        System.out.printf("as small changes   %,10.0f MB per second, %,.0f times less%n", changes * change / 1e6, doc / change);
        System.out.printf("document servers   %,10d if one takes care of 20,000 open documents%n", openDocs / 20_000);
        double day = changes / 5 * change * 86_400;
        System.out.printf("history            %10.1f TB per day, with an average of a fifth of the busy hour%n", day / 1e12);
    }
}
