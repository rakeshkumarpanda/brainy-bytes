//@note The columns data and write are a map of TreeMaps. A TreeMap keeps its keys in order, so floorEntry finds the newest entry that is not later than a moment without looking at all of them.
// Transactions over a plain key value store. No coordinator remembers anything, the cells remember it all.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    record Lock(int start, String primary) {}

    /** Each key has three columns: data (by start time), lock, and write (commit time -> start time). */
    static class Store {
        final Map<String, TreeMap<Integer, Integer>> data = new HashMap<>();
        final Map<String, Lock> lock = new HashMap<>();
        final Map<String, TreeMap<Integer, Integer>> write = new HashMap<>();
        int clock = 0;

        int now() {                                        // the oracle: every number once, always larger
            clock++;
            return clock;
        }

        TreeMap<Integer, Integer> writes(String key) {
            return write.computeIfAbsent(key, k -> new TreeMap<>());
        }

        Integer get(String key, int at) {
            Lock l = lock.get(key);
            if (l != null && l.start() <= at) clean(key, l);      // somebody left a lock behind, find out what became of it
            var newest = writes(key).floorEntry(at);
            return newest == null ? null : data.get(key).get(newest.getValue());
        }

        void clean(String key, Lock l) {
            Integer done = null;                           // the commit time of the primary
            for (var w : writes(l.primary()).entrySet()) {
                if (w.getValue() == l.start()) done = w.getKey();
            }
            if (done != null) {                            // the primary was committed: roll forward
                writes(key).put(done, l.start());
                System.out.println("   (a reader finishes " + key + " for a dead client)");
            } else {                                       // not committed: take everything back
                System.out.println("   (a reader takes back the lock on " + key + ")");
                unlock(l.primary(), l.start());
            }
            lock.remove(key);
        }

        /** Takes a lock away, but only if it belongs to this transaction. */
        void unlock(String key, int start) {
            Lock l = lock.get(key);
            if (l != null && l.start() == start) lock.remove(key);
        }
    }

    static class Client {
        final Store s;
        final int start;
        final Map<String, Integer> changes = new LinkedHashMap<>();       // keeps the order, the first key is the primary

        Client(Store store) {
            s = store;
            start = store.now();
        }

        String commit(String dies) {
            List<String> keys = new ArrayList<>(changes.keySet());
            for (String k : keys) {                        // phase 1: lock and write, but nobody sees it
                boolean newer = s.writes(k).higherKey(start) != null;
                if (newer || s.lock.containsKey(k)) {
                    for (String u : keys) s.unlock(u, start);
                    return "conflict, try again";
                }
                s.lock.put(k, new Lock(start, keys.get(0)));
                s.data.computeIfAbsent(k, x -> new TreeMap<>()).put(start, changes.get(k));
            }
            if (dies.equals("before")) return "client dies before the commit point";
            int at = s.now();
            for (String k : keys) {                        // phase 2: the first key decides everything
                s.writes(k).put(at, start);
                s.lock.remove(k);
                if (dies.equals("after")) return "client dies right after the commit point";
            }
            return "committed at " + at;
        }
    }

    static final Store s = new Store();

    static String transfer(int amount, String dies) {
        Client t = new Client(s);
        int a = s.get("asha", t.start), b = s.get("bilal", t.start);
        t.changes.put("asha", a - amount);
        t.changes.put("bilal", b + amount);
        return t.commit(dies);
    }

    static String look() {
        int at = s.now();
        return "asha " + s.get("asha", at) + ", bilal " + s.get("bilal", at);
    }

    public static void main(String[] args) {
        Client first = new Client(s);
        first.changes.put("asha", 100);
        first.changes.put("bilal", 100);
        System.out.println("open accounts: " + first.commit("") + " | " + look());
        System.out.println("transfer 30:   " + transfer(30, "") + " | " + look());
        System.out.println("transfer 20:   " + transfer(20, "before"));
        System.out.println("   " + look());
        System.out.println("transfer 10:   " + transfer(10, "after"));
        System.out.println("   " + look());
        Client x = new Client(s), y = new Client(s);
        x.changes.put("asha", 1);
        y.changes.put("asha", 2);
        System.out.println("two at once:   " + x.commit("") + " and " + y.commit(""));
    }
}
