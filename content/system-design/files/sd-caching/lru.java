// 2.2 Caching patterns and failures
// Program "lru" in Java, from the Brainy Bytes System Design subject.
// Run it with java lru.java (Java 21 or newer).

// An LRU cache in a few lines. The map keeps the order, the oldest entry is at the front.
import java.util.LinkedHashMap;

public class Main {
    static class LRU {
        final int size;
        final LinkedHashMap<String, String> data = new LinkedHashMap<>(16, 0.75f, true);

        LRU(int size) {
            this.size = size;
        }

        String get(String key) {
            return data.get(key);               // used just now, so the map puts it at the back
        }

        String put(String key, String value) {
            data.put(key, value);
            if (data.size() > size) {
                String old = data.keySet().iterator().next();
                data.remove(old);
                return old;
            }
            return null;
        }
    }

    public static void main(String[] args) {
        LRU cache = new LRU(3);
        for (String key : "A B C A D E A".split(" ")) {
            if (cache.get(key) == null) {
                String thrown = cache.put(key, "page " + key);
                System.out.println(key + " miss   throws out " + (thrown == null ? "nothing" : thrown)
                        + "   now " + String.join(" ", cache.data.keySet()));
            } else {
                System.out.println(key + " hit                      now " + String.join(" ", cache.data.keySet()));
            }
        }
    }
}
