// 8.1 URL shortener and pastebin
// Program "estimate" in Java, from the Brainy Bytes System Design subject.
// Run it with java estimate.java (Java 21 or newer).

// The shortener in numbers. Everything in the first block is an assumption that you should say aloud.
public class Main {
    public static void main(String[] args) {
        long newLinksAMonth = 100_000_000;
        int clicksPerLink = 100;
        int bytesPerLink = 500;
        int years = 5;

        final int DAY = 86_400;
        double writes = newLinksAMonth / (30.0 * DAY);
        double reads = writes * clicksPerLink;
        double links = newLinksAMonth * 12 * years;
        System.out.printf("new links   %,8.0f per second%n", writes);
        System.out.printf("clicks      %,8.0f per second, %,.0f in the busy hour%n", reads, reads * 5);
        System.out.printf("links kept  %,8.0f billion after %d years, %.0f TB%n", links / 1e9, years, links * bytesPerLink / 1e12);
        System.out.println();
        System.out.println("length   possible codes   used after five years   one guess in ... is right");
        for (int length : new int[] {5, 6, 7, 8, 11}) {
            double codes = Math.pow(62, length);
            double used = links / codes;
            String guess = used >= 1 ? "every one" : String.format("%,.0f", 1 / used);
            System.out.printf("%6d   %14.2e   %20.4f%%   %s%n", length, codes, 100 * Math.min(used, 1), guess);
        }
    }
}
