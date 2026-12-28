//== starter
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
//== solution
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
//== tests
parseRequest("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n")
parseRequest("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas")
parseRequest("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").headers().toString().replace("=", ": ")
