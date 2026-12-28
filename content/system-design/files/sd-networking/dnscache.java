// 1.2 Networking that changes designs
// Program "dnscache" in Java, from the Brainy Bytes System Design subject.
// Run it with java dnscache.java (Java 21 or newer).

// A resolver with a cache. Each lookup is (minute, name). The TTL says how long an answer may be kept.
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Main {
    record Lookup(int minute, String name) {}

    public static void main(String[] args) {
        int ttl = 5;                                           // minutes
        var lookups = List.of(
                new Lookup(0, "shop.example"), new Lookup(1, "shop.example"), new Lookup(3, "img.example"),
                new Lookup(4, "shop.example"), new Lookup(6, "shop.example"), new Lookup(7, "img.example"),
                new Lookup(12, "shop.example"));

        Map<String, Integer> cache = new HashMap<>();          // name -> minute the cached answer expires
        int upstream = 0;
        for (Lookup look : lookups) {
            Integer expires = cache.get(look.name());
            if (expires != null && look.minute() < expires) {
                System.out.printf("minute %2d %-13s from cache (expires at %d)%n", look.minute(), look.name(), expires);
            } else {
                upstream++;
                cache.put(look.name(), look.minute() + ttl);
                System.out.printf("minute %2d %-13s asked the authoritative server%n", look.minute(), look.name());
            }
        }
        System.out.println(upstream + " of " + lookups.size() + " lookups left the resolver");
    }
}
