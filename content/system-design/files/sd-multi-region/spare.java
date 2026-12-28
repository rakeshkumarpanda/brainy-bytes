// 7.5 Several regions and disaster recovery
// Program "spare" in Java, from the Brainy Bytes System Design subject.
// Run it with java spare.java (Java 21 or newer).

// How full may each region be, so that the others can carry its customers when it is gone?
public class Main {
    public static void main(String[] args) {
        double total = 900;                       // requests per second of the whole shop, in hundreds

        System.out.println("regions   load each   room each needs   bought in all   idle on a normal day");
        for (int n : new int[] {2, 3, 4, 6}) {
            double normal = total / n;
            double needed = total / (n - 1);      // one region is gone, the rest shares everything
            double bought = needed * n;
            System.out.printf("%4d      %7.0f      %9.0f       %9.0f          %7.0f%%%n",
                    n, normal, needed, bought, 100 * (1 - total / bought));
        }
    }
}
