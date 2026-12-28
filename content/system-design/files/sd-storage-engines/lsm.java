// 3.3 Logs, LSM trees and B-trees
// Program "lsm" in Java, from the Brainy Bytes System Design subject.
// Run it with java lsm.java (Java 21 or newer).

// A small LSM tree: a memtable, sorted files, reading from new to old, and a merge.
import java.util.ArrayList;
import java.util.List;
import java.util.TreeMap;

public class Main {
    static final int LIMIT = 4;                                  // entries in the memtable
    static final String GONE = null;                             // the tombstone

    record Entry(int key, String value) {
        @Override
        public String toString() {
            return "(" + key + ", " + value + ")";
        }
    }

    record Found(String value, int looked) {}

    static class Tree {
        TreeMap<Integer, String> memtable = new TreeMap<>();
        List<List<Entry>> files = new ArrayList<>();             // newest first, each a sorted list of entries
        int written = 0;                                         // entries written to disk, for the write amplification

        static List<Entry> sortedFile(TreeMap<Integer, String> table) {
            List<Entry> file = new ArrayList<>();
            for (int key : table.keySet()) file.add(new Entry(key, table.get(key)));
            return file;
        }

        void put(int key, String value) {
            memtable.put(key, value);
            if (memtable.size() == LIMIT) {
                files.add(0, sortedFile(memtable));
                written += LIMIT;
                memtable = new TreeMap<>();
            }
        }

        static Entry search(List<Entry> file, int key) {
            int low = 0, high = file.size() - 1;
            while (low <= high) {                                // halving, because the file is sorted
                int middle = (low + high) / 2;
                Entry e = file.get(middle);
                if (e.key() == key) return e;
                if (e.key() < key) low = middle + 1;
                else high = middle - 1;
            }
            return null;
        }

        Found get(int key) {
            if (memtable.containsKey(key)) return new Found(memtable.get(key), 0);
            int looked = 0;
            for (List<Entry> file : files) {
                looked++;
                Entry e = search(file, key);
                if (e != null) return new Found(e.value(), looked);
            }
            return new Found(null, looked);
        }

        void compact() {
            TreeMap<Integer, String> newest = new TreeMap<>();
            for (int i = files.size() - 1; i >= 0; i--) {        // oldest first, so newer values overwrite
                for (Entry e : files.get(i)) newest.put(e.key(), e.value());
            }
            List<Entry> alive = new ArrayList<>();
            for (Entry e : sortedFile(newest)) if (e.value() != GONE) alive.add(e);
            files = new ArrayList<>();
            files.add(alive);
            written += alive.size();
        }
    }

    public static void main(String[] args) {
        Tree t = new Tree();
        int n = 0;
        for (int key : new int[] {5, 9, 2, 7,  5, 1, 8, 2,  9, 3, 5, 6}) t.put(key, "v" + ++n);
        t.put(7, GONE);
        t.put(4, "v13");
        t.put(6, GONE);
        t.put(8, "v14");

        for (List<Entry> file : t.files) System.out.println(file);
        for (int key : new int[] {8, 1, 7, 100}) {
            Found found = t.get(key);
            System.out.println("get " + key + ": " + found.value() + ", " + found.looked() + " files opened");
        }
        t.compact();
        System.out.println("after compaction: " + t.files.get(0));
        Found one = t.get(1);
        System.out.println("get 1: (" + one.value() + ", " + one.looked() + ")  entries written for 16 puts: " + t.written);
    }
}
