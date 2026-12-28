// 3.3 Logs, LSM trees and B-trees
// Program "trees" in Java, from the Brainy Bytes System Design subject.
// Run it with java trees.java (Java 21 or newer).

// How many levels does a tree of pages need, and what do the two kinds of engine write?
public class Main {
    static final int PAGE = 8192;
    static final double FULL = 0.7;

    static int levels(int rows, int perPage) {
        int pages = rows, depth = 0;
        while (pages > 1) {
            pages = (pages + perPage - 1) / perPage;       // divide and round up
            depth++;
        }
        return depth;
    }

    public static void main(String[] args) {
        for (int rows : new int[] {1_000_000, 1_000_000_000}) {
            for (int entry : new int[] {20, 100}) {
                int perPage = (int) (PAGE * FULL / entry);     // entries that fit into one page
                System.out.printf("%,13d rows, %3d bytes per entry: %3d per page, %d levels%n",
                        rows, entry, perPage, levels(rows, perPage));
            }
        }

        System.out.println();
        double row = 100;                                  // a small row of 100 bytes is changed
        double btree = 2 * PAGE + 2 * row;                 // worst case: the page in full in the log, and once in its place
        System.out.printf("B-tree, one lonely change in a page: %.0f bytes written for each byte%n", btree / row);
        System.out.printf("B-tree, 40 changes in the same page: %.0f bytes%n", (2 * PAGE + 40 * row) / (40 * row));
        int lsm = 0;
        for (int part : new int[] {1, 1, 2, 10, 10, 10}) lsm += part;   // log, first file, small merge, then three levels of tenfold size
        System.out.printf("LSM tree with levels up to 512 GB:   %d bytes%n", lsm);
    }
}
