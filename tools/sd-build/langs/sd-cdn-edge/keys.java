//@note The address is cut at the first "://", "?" and "/", which is enough for these five. For all other addresses Java has the class java.net.URI.
// The same picture under five addresses. A good cache key treats them as one.
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

public class Main {
    static final Set<String> IGNORE = Set.of("utm_source", "utm_medium", "fbclid", "session");

    static String key(String address) {
        String rest = address.substring(address.indexOf("://") + 3);
        int mark = rest.indexOf('?'), slash = rest.indexOf('/');
        String host = rest.substring(0, slash), path = rest.substring(slash, mark);
        List<String> kept = new ArrayList<>();
        for (String pair : rest.substring(mark + 1).split("&")) {
            if (!IGNORE.contains(pair.split("=")[0])) kept.add(pair);
        }
        Collections.sort(kept);
        String query = kept.isEmpty() ? "" : "?" + String.join("&", kept);
        return host.toLowerCase() + path + query;
    }

    public static void main(String[] args) {
        List<String> requests = List.of(
                "https://Shop.example/shoes?size=42&color=red",
                "https://shop.example/shoes?color=red&size=42",
                "https://shop.example/shoes?color=red&size=42&utm_source=mail",
                "https://shop.example/shoes?color=red&size=42&fbclid=x81",
                "https://shop.example/shoes?color=red&size=43");
        Set<String> plain = new HashSet<>(), clean = new HashSet<>();
        for (String url : requests) {
            String a = plain.add(url) ? "miss" : "hit ";            // add says false if it was already there
            String b = clean.add(key(url)) ? "miss" : "hit ";
            System.out.println("whole address: " + a + "   clean key: " + b + "   " + key(url));
        }
        System.out.println("copies stored: " + plain.size() + " against " + clean.size());
    }
}
