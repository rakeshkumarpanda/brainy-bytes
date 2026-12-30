//@note The server is the small web server of the JDK, the client is java.net.http.HttpClient, and Gson writes the JSON. HttpClient shows only the number of a status and not its name, because HTTP/2 has dropped the name.
//@varies The Java client prints the status without its name, so you see 200 and not 200 OK.
// A small REST API for orders, with real status codes and errors in the format of RFC 9457.
import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonSyntaxException;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    record Order(int id, int cups, String state) {}

    record NewOrder(int cups, String town) {}

    record Mistake(String field, String problem) {}

    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final Gson JSON = new Gson();
    static final HttpClient CLIENT = HttpClient.newHttpClient();
    static final TreeMap<Integer, Order> orders = new TreeMap<>(Map.of(1, new Order(1, 2, "paid")));

    //@ Every expected error of this API is thrown as one of these.
    static class Problem extends Exception {
        final int status;
        final JsonObject body = new JsonObject();

        Problem(int status, String kind, String title) {
            this.status = status;
            body.addProperty("type", "https://shop.example/problems/" + kind);
            body.addProperty("title", title);
            body.addProperty("status", status);
        }

        Problem with(String name, Object value) {
            body.add(name, JSON.toJsonTree(value));
            return this;
        }
    }

    static void answer(HttpExchange exchange, int status, Object body, String kind) throws IOException {
        byte[] raw = body == null ? new byte[0] : JSON.toJson(body).getBytes();
        if (body != null) exchange.getResponseHeaders().set("Content-Type", kind);
        exchange.sendResponseHeaders(status, body == null ? -1 : raw.length);       // -1 means that there is no body
        exchange.getResponseBody().write(raw);
    }

    static Order find(String path) throws Problem {
        Order order = orders.get(Integer.parseInt(path.substring("/orders/".length())));
        //@ The address is well formed, but there is nothing behind it.
        if (order == null) throw new Problem(404, "no-such-order", "There is no such order").with("instance", path);
        return order;
    }

    static Order create(String text) throws Problem {                               // POST /orders makes a new order
        NewOrder data;
        try {
            data = JSON.fromJson(text, NewOrder.class);             // a missing number becomes 0
        } catch (JsonSyntaxException e) {
            //@ The text cannot even be read.
            throw new Problem(400, "not-json", "The body is not valid JSON");
        }
        List<Mistake> errors = new ArrayList<>();
        if (data.cups() < 1 || data.cups() > 20) errors.add(new Mistake("cups", "must be a whole number from 1 to 20"));
        if (data.town() == null) errors.add(new Mistake("town", "is missing"));
        //@ The text can be read, but its content makes no sense. All mistakes come in one answer.
        if (!errors.isEmpty()) throw new Problem(422, "invalid-order", "The order has mistakes").with("errors", errors);
        int number = orders.lastKey() + 1;
        orders.put(number, new Order(number, data.cups(), "new"));
        return orders.get(number);
    }

    static void delete(String path) throws Problem {
        Order order = find(path);
        if (order.state().equals("paid")) {
            //@ The request is fine, but the present state forbids it.
            throw new Problem(409, "already-paid", "A paid order cannot be deleted").with("detail", "Ask for a refund.").with("state", "paid");
        }
        orders.remove(order.id());
    }

    static void api(HttpExchange exchange) throws IOException {                     // one place that turns every Problem into an answer
        String path = exchange.getRequestURI().getPath();
        try {
            switch (exchange.getRequestMethod()) {
                case "GET" -> answer(exchange, 200, find(path), "application/json");
                case "POST" -> {
                    Order order = create(new String(exchange.getRequestBody().readAllBytes()));
                    exchange.getResponseHeaders().set("Location", "/orders/" + order.id());
                    //@ Something new exists now, and Location says where.
                    answer(exchange, 201, order, "application/json");
                }
                case "DELETE" -> {
                    delete(path);
                    //@ It worked, and there is nothing to say.
                    answer(exchange, 204, null, null);
                }
                default -> answer(exchange, 405, null, null);
            }
        } catch (Problem p) {
            //@ The media type of RFC 9457.
            answer(exchange, p.status, p.body, "application/problem+json");
        } finally {
            exchange.close();
        }
    }

    static void call(String method, String path, String body) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + path)).method(method, BodyPublishers.ofString(body)).build();
        var answer = CLIENT.send(request, BodyHandlers.ofString());
        String location = answer.headers().firstValue("Location").map(where -> ", Location " + where).orElse("");
        System.out.println(method + " " + path + "\n   " + answer.statusCode() + location);
        if (!answer.body().isEmpty()) System.out.println("   " + answer.body());
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/orders", Main::api);
        server.start();
        call("GET", "/orders/1", "");
        call("POST", "/orders", "{\"cups\": 3, \"town\": \"Pune\"}");
        call("GET", "/orders/2", "");
        call("POST", "/orders", "{\"cups\": 500}");
        call("POST", "/orders", "{cups: 3");
        call("DELETE", "/orders/1", "");
        call("DELETE", "/orders/2", "");
        call("DELETE", "/orders/2", "");
        server.stop(0);
    }
}
