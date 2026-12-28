//@note The class URI takes an address apart, and resolve turns a relative link into a full one. It keeps the query as one text, so the parts between the & signs are split and sorted by hand.
// Six spellings, and how many pages are really behind them.
import java.net.URI;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

public class Main {
    static final Set<String> NOISE = Set.of("utm_source", "utm_medium", "sessionid", "ref");       // parts that never change the page
    static final Map<String, Integer> USUAL_PORT = Map.of("http", 80, "https", 443);
    static final URI PAGE = URI.create("https://shop.example/tea/");

    static String clean(String link) {
        URI uri = PAGE.resolve(link);                                // a relative link becomes a full address
        String address = uri.getScheme() + "://" + uri.getHost().toLowerCase();
        if (uri.getPort() != -1 && uri.getPort() != USUAL_PORT.get(uri.getScheme())) address += ":" + uri.getPort();
        address += uri.getRawPath().isEmpty() ? "/" : uri.getRawPath();
        if (uri.getRawQuery() == null) return address;
        String query = Arrays.stream(uri.getRawQuery().split("&"))
                .filter(part -> !NOISE.contains(part.split("=")[0]))
                .sorted()
                .collect(Collectors.joining("&"));
        return query.isEmpty() ? address : address + "?" + query;    // the part after # is dropped
    }

    public static void main(String[] args) {
        var links = List.of("green?size=2&colour=red", "https://SHOP.example/tea/green?colour=red&size=2",
                "https://shop.example:443/tea/green?size=2&colour=red&utm_source=mail", "green?size=2&colour=red#price",
                "../coffee", "http://shop.example/coffee");
        Set<String> seen = new HashSet<>();
        for (String link : links) {
            String address = clean(link);
            System.out.println((seen.add(address) ? "new  " : "seen ") + address);
        }
        System.out.println(links.size() + " links, " + seen.size() + " addresses");
    }
}
