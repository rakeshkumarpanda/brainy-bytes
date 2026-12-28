// 2.4 Object and blob storage
// Program "ifmatch" in Java, from the Brainy Bytes System Design subject.
// Run it with java ifmatch.java (Java 21 or newer).

// Two people edit the same object. Without a condition the later one silently wins.
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;

public class Main {
    record Found(String body, String tag) {}

    static class Store {
        private final Map<String, String> data = new HashMap<>();

        Found get(String key) throws NoSuchAlgorithmException {
            String body = data.get(key);
            byte[] digest = MessageDigest.getInstance("MD5").digest(body.getBytes());
            return new Found(body, HexFormat.of().formatHex(digest).substring(0, 6));
        }

        int put(String key, String body, String ifMatch, String ifNoneMatch) throws NoSuchAlgorithmException {
            if ("*".equals(ifNoneMatch) && data.containsKey(key)) return 412;
            if (ifMatch != null && !get(key).tag().equals(ifMatch)) return 412;     // precondition failed: somebody was faster
            data.put(key, body);
            return 200;
        }
    }

    static void bothEdit(boolean careful) throws NoSuchAlgorithmException {
        Store store = new Store();
        store.put("list", "milk", null, null);
        Found asha = store.get("list");
        Found ben = store.get("list");
        int first = store.put("list", asha.body() + ", eggs", careful ? asha.tag() : null, null);
        int second = store.put("list", ben.body() + ", rice", careful ? ben.tag() : null, null);
        System.out.println("  Asha " + first + "  Ben " + second);
        while (second == 412) {                                 // read again, change again, try again
            ben = store.get("list");
            second = store.put("list", ben.body() + ", rice", ben.tag(), null);
            System.out.println("  Ben tries again: " + second);
        }
        System.out.println("  the list: " + store.get("list").body());
    }

    public static void main(String[] args) throws NoSuchAlgorithmException {
        System.out.println("no condition");
        bothEdit(false);
        System.out.println("only if nobody changed it");
        bothEdit(true);
        Store s = new Store();
        System.out.println("create if new: " + s.put("job-7.lock", "worker 1", null, "*") + " " + s.put("job-7.lock", "worker 2", null, "*"));
    }
}
