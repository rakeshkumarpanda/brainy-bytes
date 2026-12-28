//@note The method read returns an Integer and not an int, because null means here that the reader has to wait.
// Two shards, stamps from honest clocks, and a reader who wants one moment everywhere.
import java.util.TreeMap;

public class Main {
    static final int E_MS = 4;                             // each clock may be wrong by this much

    static class Shard {
        //@ A TreeMap is sorted by the stamps, so floorEntry finds the newest version that is not later than a moment.
        final TreeMap<Integer, Integer> versions = new TreeMap<>();
        boolean prepared = false;
        int preparedStamp, preparedValue;
        int last = 0;                                      // the latest stamp that this shard has given out

        Shard(int value) {
            versions.put(0, value);
        }

        /** Promise, and name a stamp that is later than everything this shard has given out. */
        int prepare(int now, int value) {
            last = Math.max(last, now) + 1;
            prepared = true;
            preparedStamp = last;
            preparedValue = value;
            return last;
        }

        void commit(int stamp) {
            versions.put(stamp, preparedValue);
            prepared = false;
            last = Math.max(last, stamp);
        }

        Integer read(int at) {
            if (prepared && preparedStamp <= at) return null;     // something may still get a stamp before this moment
            return versions.floorEntry(at).getValue();
        }
    }

    public static void main(String[] args) {
        Shard delhi = new Shard(100), london = new Shard(100);
        int real = 1000;                                   // the true time in ms, nobody knows this number exactly
        int p1 = delhi.prepare(real + 2, 70), p2 = london.prepare(real - 3, 130);
        System.out.println("proposed stamps: delhi " + p1 + "  london " + p2);
        int latest = real + 3 + E_MS;                      // the coordinator's clock is 3 ms ahead, plus the error
        int stamp = Math.max(Math.max(p1, p2), latest);
        System.out.println("commit stamp: " + stamp);
        System.out.println("a reader asks for the moment 1005 now: " + delhi.read(1005) + " " + london.read(1005) + " (both must wait)");
        while (real + 3 - E_MS <= stamp) real++;           // commit wait
        System.out.println("answer to the client at true time " + real + " after waiting " + (real - 1000) + " ms");
        delhi.commit(stamp);
        london.commit(stamp);
        for (int at : new int[] {999, 1006, 1007, 1020}) {
            int a = delhi.read(at), b = london.read(at);
            System.out.printf("read at %d: delhi %3d  london %3d  sum %d%n", at, a, b, a + b);
        }
    }
}
