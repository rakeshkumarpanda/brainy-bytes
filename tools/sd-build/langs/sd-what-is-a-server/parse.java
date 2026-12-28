//@note The header names and values go into a HashMap, which does the work of the dictionary in the Python version. The number 2 in split means: cut only once, at the first place.
// What a server receives: plain text lines. This parser reads an HTTP/1.1 request the way a server does.
import java.util.HashMap;
import java.util.Map;

public class Main {
    public static void main(String[] args) {
        String raw = "GET /menu?table=7 HTTP/1.1\r\n"
                + "Host: shop.example\r\n"
                + "Accept: text/html\r\n"
                + "Cookie: session=ab12\r\n"
                + "\r\n";

        String[] parts = raw.split("\r\n\r\n", 2);
        String head = parts[0], body = parts[1];
        String[] lines = head.split("\r\n");
        String[] first = lines[0].split(" ");
        String method = first[0], target = first[1], version = first[2];
        String[] address = target.split("\\?", 2);
        String path = address[0];
        String query = address.length > 1 ? address[1] : "";
        Map<String, String> headers = new HashMap<>();
        for (int i = 1; i < lines.length; i++) {
            String[] pair = lines[i].split(":", 2);
            headers.put(pair[0].strip().toLowerCase(), pair[1].strip());
        }

        System.out.println("method : " + method);
        System.out.println("path   : " + path);
        System.out.println("query  : " + query);
        System.out.println("version: " + version);
        System.out.println("host   : " + headers.get("host"));
        System.out.println("cookie : " + headers.get("cookie"));
        System.out.println("body   : \"" + body + "\"");
    }
}
