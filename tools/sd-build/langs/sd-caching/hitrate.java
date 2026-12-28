// What a hit rate means for the user and for the database.
public class Main {
    public static void main(String[] args) {
        int requests = 10_000;            // reads per second
        int cacheMs = 1, dbMs = 20;       // one look in the cache, one query

        System.out.println("hit rate   average time   queries per second at the database");
        for (int hit : new int[] {0, 50, 80, 90, 95, 99}) {
            int miss = 100 - hit;
            double average = cacheMs + dbMs * miss / 100.0;     // everybody pays the look, only misses pay the query
            int queries = requests * miss / 100;
            System.out.printf("%4d%%      %5.1f ms       %,6d%n", hit, average, queries);
        }
    }
}
