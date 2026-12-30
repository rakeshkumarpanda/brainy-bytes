//@note HttpServer and HttpClient come with the JDK. The JSON is read and written by the library Gson, and two JsonObjects are equal if their contents are equal. A ByteBuffer writes a number with the largest part first, unless you ask for the other order.
// A small schema registry over HTTP: it gives every schema a number and refuses changes that break readers.
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final List<JsonObject> schemas = new ArrayList<>();          // all schemas
    static final List<Integer> history = new ArrayList<>();             // and the numbers in order
    static final HttpClient client = HttpClient.newHttpClient();

    record Reply(int status, JsonObject body) {}

    static List<String> names(JsonObject schema) {
        return schema.getAsJsonArray("fields").asList().stream()
                .map(field -> field.getAsJsonObject().get("name").getAsString()).toList();
    }

    //@ The rule for backward compatibility: a new field needs a default, or a new reader cannot read old data.
    static List<String> breaks(JsonObject old, JsonObject fresh) {      // can a new reader read old data?
        List<String> known = names(old), bad = new ArrayList<>();
        for (JsonElement field : fresh.getAsJsonArray("fields")) {
            String name = field.getAsJsonObject().get("name").getAsString();
            if (!known.contains(name) && !field.getAsJsonObject().has("default")) bad.add(name);
        }
        return bad;
    }

    static void answer(HttpExchange exchange, int status, JsonObject body) throws IOException {
        byte[] raw = body.toString().getBytes();
        exchange.sendResponseHeaders(status, raw.length);
        exchange.getResponseBody().write(raw);
        exchange.close();
    }

    static JsonObject pair(String name, Object value) {
        var object = new JsonObject();
        if (value instanceof Integer number) object.addProperty(name, number);
        else object.addProperty(name, value.toString());
        return object;
    }

    static void handle(HttpExchange exchange) throws IOException {
        if (exchange.getRequestMethod().equals("GET")) {
            String[] parts = exchange.getRequestURI().getPath().split("/");
            answer(exchange, 200, schemas.get(Integer.parseInt(parts[parts.length - 1])));
            return;
        }
        JsonObject fresh = JsonParser.parseString(new String(exchange.getRequestBody().readAllBytes())).getAsJsonObject();
        if (schemas.contains(fresh)) {                                  // known already: the same number again
            answer(exchange, 200, pair("id", schemas.indexOf(fresh)));
            return;
        }
        List<String> bad = history.isEmpty() ? List.of() : breaks(schemas.get(history.getLast()), fresh);
        if (!bad.isEmpty()) {
            //@ Status 409 means conflict. The schema is not stored.
            answer(exchange, 409, pair("error", "not backward compatible: " + String.join(", ", bad) + " has no default"));
            return;
        }
        //@ The number is the place in the list. It never changes.
        schemas.add(fresh);
        history.add(schemas.size() - 1);
        answer(exchange, 200, pair("id", schemas.size() - 1));
    }

    static Reply call(String path, JsonObject body) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + path));
        if (body != null) request.POST(BodyPublishers.ofString(body.toString()));
        var response = client.send(request.build(), BodyHandlers.ofString());
        return new Reply(response.statusCode(), JsonParser.parseString(response.body()).getAsJsonObject());
    }

    static JsonObject order(String moreFields) {
        return JsonParser.parseString("""
            {"name": "Order", "fields": [{"name": "id", "type": "int"}, {"name": "item", "type": "string"} %s]}
            """.formatted(moreFields)).getAsJsonObject();
    }

    static void register(String name, JsonObject schema) throws IOException, InterruptedException {
        Reply reply = call("/schemas", schema);
        System.out.printf("%-17s %d %s%n", name, reply.status(), reply.body());
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::handle);
        server.start();

        JsonObject v3 = order(", {\"name\": \"city\", \"type\": \"string\", \"default\": \"unknown\"}");
        //@ Version 1, then a careless change, then the same change with a default.
        register("version 1", order(""));
        register("city, no default", order(", {\"name\": \"city\", \"type\": \"string\"}"));
        register("city, default", v3);

        // A message carries one marker byte, the number of its schema in 4 bytes, and then the data.
        int number = call("/schemas", v3).body().get("id").getAsInt();
        byte[] data = "\u0036\brice\bPune".getBytes();
        //@ Four bytes, the largest part first.
        byte[] message = ByteBuffer.allocate(5 + data.length).put((byte) 0).putInt(number).put(data).array();
        System.out.println("message: " + HexFormat.ofDelimiter(" ").formatHex(message));
        //@ The reader takes the first five bytes apart and asks for this number.
        int found = ByteBuffer.wrap(message).getInt(1);
        System.out.println("the reader asks for schema " + found + " -> " + names(call("/schemas/" + found, null).body()));
        server.stop(0);
        client.close();
    }
}
