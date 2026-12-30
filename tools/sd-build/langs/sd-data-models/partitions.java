//@note The text speaks of the function insort of Python. Here a TreeMap keeps the rows of a partition sorted by the hour, wherever a new row belongs. A record is a good key for a map, because two records with the same content are equal.
// A tiny wide column table: a hash of the partition key picks the machine, the rows inside stay sorted.
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    record Key(String channel, int day) {                 // the partition key
        @Override
        public String toString() {
            return "('" + channel + "', " + day + ")";
        }
    }

    static final int MACHINES = 3;
    // machine -> partition key -> sorted rows, hour is the clustering key
    static final List<Map<Key, TreeMap<Integer, String>>> store = new ArrayList<>();

    static int machineOf(Key key) {                       // a simple hash, so that every run gives the same result
        int h = 7;
        for (char letter : key.toString().toCharArray()) h = (h * 31 + letter) % 9973;
        return h % MACHINES;
    }

    static void insert(String channel, int day, int hour, String text) {
        Key key = new Key(channel, day);
        store.get(machineOf(key)).computeIfAbsent(key, k -> new TreeMap<>()).put(hour, text);
    }

    static List<String> newest(String channel, int day, int n) {
        Key key = new Key(channel, day);
        List<String> found = new ArrayList<>();           // one machine, one partition, the last rows
        TreeMap<Integer, String> rows = store.get(machineOf(key)).getOrDefault(key, new TreeMap<>());
        for (int hour : rows.descendingKeySet()) {
            if (found.size() == n) break;
            found.add("(" + hour + ", '" + rows.get(hour) + "')");
        }
        return found;
    }

    public static void main(String[] args) {
        for (int i = 0; i < MACHINES; i++) store.add(new LinkedHashMap<>());
        insert("family", 1, 9, "good morning");
        insert("work", 1, 10, "meeting at noon");
        insert("family", 1, 12, "lunch is ready");
        insert("family", 1, 11, "a late message");
        insert("family", 2, 8, "new day");

        System.out.println("newest two of family on day 1: " + newest("family", 1, 2));
        int looked = 0;
        for (int i = 0; i < MACHINES; i++) {
            List<String> parts = new ArrayList<>();
            for (var partition : store.get(i).entrySet()) {
                parts.add(partition.getKey() + ": " + partition.getValue().size());
                looked += partition.getValue().size();
            }
            System.out.println("machine " + (i + 1) + " holds {" + String.join(", ", parts) + "}");
        }

        String wanted = "lunch is ready";
        System.out.println("who wrote '" + wanted + "'? no key given, so all " + looked + " rows on all "
                + MACHINES + " machines must be read");
    }
}
