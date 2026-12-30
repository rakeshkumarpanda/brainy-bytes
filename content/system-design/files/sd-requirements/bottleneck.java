// 1.4 Requirements, availability and scalability
// Program "bottleneck" in Java, from the Brainy Bytes System Design subject.
// Run it with java bottleneck.java (Java 21 or newer).

// Adding app servers helps until something they share is full. Here they share one database.
public class Main {
    public static void main(String[] args) {
        int oneApp = 500;               // requests a second one app server can handle
        int database = 4_000;           // queries a second the database can handle
        int queriesEach = 2;            // queries one request needs

        for (double cacheHit : new double[] {0.0, 0.8}) {
            double dbLimit = database / (queriesEach * (1 - cacheHit));         // only cache misses reach the database
            System.out.printf("cache answers %.0f%% of the queries, so the database allows %,.0f requests a second%n", cacheHit * 100, dbLimit);
            for (int apps : new int[] {1, 2, 4, 8, 16, 32}) {
                double served = Math.min(apps * oneApp, dbLimit);
                String full = apps * oneApp > dbLimit ? "database" : "app servers";
                System.out.printf("  %2d app servers -> %,6.0f requests a second, limited by the %s%n", apps, served, full);
            }
        }
    }
}
