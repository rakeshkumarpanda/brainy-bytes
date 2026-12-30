//@note A lost piece is null here, so the pieces are Integer objects and not plain int values. Math.floorMod is the remainder that stays positive, as % does in Python, and BigInteger.modInverse finds the inverse.
// Erasure coding with numbers you can follow: 4 pieces of data, 2 extra pieces, and any 4 of the 6 are enough.
import java.math.BigInteger;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class Main {
    static final int P = 257;                                   // all sums are taken modulo this prime
    static final int K = 4, N = 6;

    record Point(int x, int y) {}

    static int inverse(int number) {
        return BigInteger.valueOf(number).modInverse(BigInteger.valueOf(P)).intValue();
    }

    // The one curve of degree K-1 through K points, read off at position x (Lagrange).
    static int at(List<Point> points, int x) {
        int total = 0;
        for (Point p : points) {
            int top = 1, bottom = 1;
            for (Point other : points) {
                if (other.x() != p.x()) {
                    //@ The formula of Lagrange: each known point gets a weight that depends only on the positions.
                    top = Math.floorMod(top * (x - other.x()), P);
                    bottom = Math.floorMod(bottom * (p.x() - other.x()), P);
                }
            }
            //@ Division modulo a prime: multiply by the inverse.
            total = (total + p.y() * top % P * inverse(bottom)) % P;
        }
        return total;
    }

    static Integer[] encode(byte[] data) {
        List<Point> points = new ArrayList<>();                 // positions 0 to 3 carry the data itself
        for (int x = 0; x < K; x++) points.add(new Point(x, data[x]));
        Integer[] pieces = new Integer[N];
        //@ Two more points on the same curve are the extra pieces.
        for (int x = 0; x < N; x++) pieces[x] = x < K ? data[x] : at(points, x);
        return pieces;
    }

    static Integer[] repair(Integer[] pieces) {
        List<Point> alive = new ArrayList<>();
        //@ It does not matter which four are left.
        for (int x = 0; x < N && alive.size() < K; x++) {
            if (pieces[x] != null) alive.add(new Point(x, pieces[x]));
        }
        if (alive.size() < K) return null;
        Integer[] whole = new Integer[N];
        for (int x = 0; x < N; x++) whole[x] = at(alive, x);
        return whole;
    }

    // Takes the pieces away whose bit is 1 in lost, so 0b10010 loses machines 1 and 4.
    static Integer[] lose(Integer[] row, int lost) {
        Integer[] left = row.clone();
        for (int x = 0; x < N; x++) {
            if ((lost >> x & 1) == 1) left[x] = null;
        }
        return left;
    }

    public static void main(String[] args) {
        byte[] text = "photo-01".getBytes();
        List<Integer[]> rows = new ArrayList<>();
        for (int i = 0; i < text.length; i += K) rows.add(encode(Arrays.copyOfRange(text, i, i + K)));
        for (Integer[] r : rows) {
            List<Integer> all = Arrays.asList(r);
            System.out.println("data " + all.subList(0, K) + "  extra " + all.subList(K, N));
        }
        Integer[] broken = lose(rows.getFirst(), 0b10010);
        System.out.println("machines 1 and 4 are gone: " + Arrays.toString(broken));
        System.out.println("repaired:                  " + Arrays.toString(repair(broken)));
        for (int count = 1; count <= 3; count++) {
            int ways = 0, good = 0;
            //@ Every possible combination of lost machines is tested. Each number below 2 to the power of N stands for one.
            for (int lost = 0; lost < 1 << N; lost++) {
                if (Integer.bitCount(lost) != count) continue;
                ways++;
                int gone = lost;
                if (rows.stream().allMatch(r -> Arrays.equals(repair(lose(r, gone)), r))) good++;
            }
            System.out.println(count + " machines lost: " + good + " of " + ways + " cases repaired");
        }
        System.out.println("space: " + (double) N / K + " times the data, three copies need 3.0 times");
    }
}
