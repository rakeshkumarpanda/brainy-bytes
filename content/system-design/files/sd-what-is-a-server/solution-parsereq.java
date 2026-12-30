// 1.1 What happens when you open a link
// Assignment: Read an HTTP request. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-parsereq.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Request(String method, String path, String query, Map<String, String> headers, String body) {
    // The tests compare this text. You do not have to change it.
    public String toString() {
        return "{method: " + method + ", path: " + path + ", query: " + query
                + ", headers: " + headers.toString().replace("=", ": ") + ", body: " + body + "}";
    }
}

static Request parseRequest(String raw) {
    String[] parts = raw.split("\r\n\r\n", 2);              // 2 means: cut only at the first place
    String[] lines = parts[0].split("\r\n");
    String[] first = lines[0].split(" ");
    String[] address = first[1].split("\\?", 2);
    Map<String, String> headers = new LinkedHashMap<>();
    for (int i = 1; i < lines.length; i++) {
        String[] pair = lines[i].split(":", 2);
        headers.put(pair[0].strip().toLowerCase(), pair[1].strip());
    }
    String query = address.length > 1 ? address[1] : "";
    return new Request(first[0], address[0], query, headers, parts[1]);
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("parseRequest(\"GET /a?x=1 HTTP/1.1\\r\\nHost: s.example\\r\\n\\r\\n\")", "{method: GET, path: /a, query: x=1, headers: {host: s.example}, body: }", () -> parseRequest("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n"));
        check("parseRequest(\"POST /orders HTTP/1.1\\r\\nHost: s\\r\\nContent-Type: text/plain\\r\\n\\r\\ntwo pizzas\")", "{method: POST, path: /orders, query: , headers: {host: s, content-type: text/plain}, body: two pizzas}", () -> parseRequest("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas"));
        check("parseRequest(\"DELETE /x HTTP/1.1\\r\\nX-Id:   7  \\r\\n\\r\\n\").headers().toString().replace(\"=\", \": \")", "{x-id: 7}", () -> parseRequest("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").headers().toString().replace("=", ": "));
    }
}
