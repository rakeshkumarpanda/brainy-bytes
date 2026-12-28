//@note Java has no ready function for combinations like itertools in Python. Here a group is a number whose bits say who belongs to it, so two groups share a member when a & b is not 0.
// Why a majority? Two groups of more than half always share a member.
import java.util.stream.IntStream;

public class Main {
    static boolean alwaysMeet(int size) {
        //@ The numbers from 0 to 31 are all groups of A, B, C, D and E. Only those with the right number of members stay.
        int[] groups = IntStream.range(0, 32).filter(g -> Integer.bitCount(g) == size).toArray();
        for (int a : groups) {
            for (int b : groups) {
                if ((a & b) == 0) return false;
            }
        }
        return true;
    }

    /** How many groups of k can be made out of n? */
    static long comb(int n, int k) {
        long count = 1;
        for (int i = 1; i <= k; i++) count = count * (n - k + i) / i;
        return count;
    }

    public static void main(String[] args) {
        for (int size = 1; size <= 5; size++) {
            System.out.println("groups of " + size + " out of 5: any two share a member: " + alwaysMeet(size));
        }

        System.out.println();
        double down = 0.01;                            // each machine is down 1 percent of the time
        System.out.println("machines   majority   may fail   no majority available");
        for (int n : new int[] {1, 2, 3, 4, 5, 7}) {
            int need = n / 2 + 1;
            double bad = 0;
            //@ No majority is left when k machines are down and fewer than need are running.
            for (int k = n - need + 1; k <= n; k++) bad += comb(n, k) * Math.pow(down, k) * Math.pow(1 - down, n - k);
            System.out.printf("%8d %10d %10d   %9.6f%%%n", n, need, n - need, bad * 100);
        }
    }
}
