//@note A StringBuilder stands for the file. All letters here are ASCII, so a position in the text is the same as the position of a byte in the file. The table of places is a LinkedHashMap, which keeps the order in which the keys came.
// A key and value store in 40 lines: a log that only grows and a table of places in memory.
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static class Store {
        record Rec(String key, String value, int after) {}

        final StringBuilder log;                                    // stands for the file on the disk
        final Map<String, Integer> place = new LinkedHashMap<>();   // key -> where its newest record begins

        Store(String oldLog) {
            log = new StringBuilder(oldLog);
            int at = 0;
            while (at < log.length()) {                             // after a restart: read the whole log once
                Rec rec = readRecord(at);
                remember(rec.key(), rec.value(), at);
                at = rec.after();
            }
        }

        Rec readRecord(int at) {
            String line = log.substring(at).split("\n")[0];
            int sign = line.indexOf("=");
            return new Rec(line.substring(0, sign), line.substring(sign + 1), at + line.length() + 1);
        }

        void remember(String key, String value, int at) {
            if (value.isEmpty()) place.remove(key);                 // an empty value is our tombstone
            else place.put(key, at);
        }

        void set(String key, String value) {
            int at = log.length();
            log.append(key).append("=").append(value).append("\n"); // always at the end, never in the middle
            remember(key, value, at);
        }

        void delete(String key) {
            set(key, "");
        }

        String get(String key) {
            Integer at = place.get(key);
            return at == null ? null : readRecord(at).value();
        }

        Store merge() {
            Store fresh = new Store("");
            for (String key : place.keySet()) fresh.set(key, get(key));
            return fresh;
        }
    }

    public static void main(String[] args) {
        Store s = new Store("");
        s.set("asha", "Pune");
        s.set("bilal", "Delhi");
        s.set("asha", "Mumbai");
        s.delete("bilal");
        s.set("chen", "Goa");
        System.out.println(s.log);
        System.out.println("places: " + s.place.toString().replace("=", ": "));
        System.out.println("asha: " + s.get("asha") + "  bilal: " + s.get("bilal"));

        Store again = new Store(s.log.toString());                  // the program was stopped and starts again
        System.out.println("after a restart: " + again.place.equals(s.place));
        Store small = s.merge();
        System.out.println("merged from " + s.log.length() + " to " + small.log.length() + " bytes: "
                + List.of(small.log.toString().split("\n")));
    }
}
