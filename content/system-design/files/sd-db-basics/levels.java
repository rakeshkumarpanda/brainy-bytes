// 3.1 Database basics for design
// Program "levels" in Java, from the Brainy Bytes System Design subject.
// Run it with java levels.java (Java 21 or newer).

// How many pages must be read to find one row? A scan reads the whole table, an index one page per level.
public class Main {
    public static void main(String[] args) {
        int rowsPerPage = 110;          // rows of our customer table that fit into one page of 8 KB
        int fanOut = 200;               // entries that fit into one page of the index

        System.out.println("        rows   pages in a scan   index levels   pages with the index");
        for (int rows : new int[] {1_000, 1_000_000, 1_000_000_000}) {
            int scan = (rows + rowsPerPage - 1) / rowsPerPage;     // divide and round up
            int levels = 1;
            long reach = fanOut;                            // a long, because it can grow beyond two billion
            while (reach < rows) {                          // every level multiplies the reach by the fan out
                reach *= fanOut;
                levels++;
            }
            System.out.printf("%,12d %,17d %14d %22d%n", rows, scan, levels, levels + 1);
        }
    }
}
