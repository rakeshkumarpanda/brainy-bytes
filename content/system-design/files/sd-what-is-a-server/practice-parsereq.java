// 1.1 What happens when you open a link
// Assignment: Read an HTTP request. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-parsereq.java (Java 21 or newer).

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
    // your code here. Use a LinkedHashMap for the headers, it keeps their order
    return new Request("", "", "", Map.of(), "");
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
