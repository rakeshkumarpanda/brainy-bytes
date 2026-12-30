//@note Records and small classes take the place of the dictionaries. The class URLEncoder writes the text of a form, and Gson writes and reads the JSON. In a project take Spring Security, which has both the client and the login server.
// OAuth 2.0 with PKCE. A print shop wants to read Asha's photos, and it never sees her password.
import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.URLDecoder;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.Base64;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Collectors;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final String BACK = "https://print.example/back";
    static final Gson JSON = new Gson();
    static final HttpClient http = HttpClient.newHttpClient();

    record Client(Set<String> redirectUris, Set<String> scopes) {}

    static class Grant {
        final String user, scope;
        boolean alive = true;

        Grant(String user, String scope) {
            this.user = user;
            this.scope = scope;
        }
    }

    static class Code {
        final String client, uri, challenge;
        final Grant grant;
        boolean used;

        Code(String client, String uri, String challenge, Grant grant) {
            this.client = client;
            this.uri = uri;
            this.challenge = challenge;
            this.grant = grant;
        }
    }

    static class Refresh {
        final Grant grant;
        boolean used;

        Refresh(Grant grant) { this.grant = grant; }
    }

    static final Map<String, Client> clients = Map.of("print-shop", new Client(Set.of(BACK), Set.of("photos.read")));
    static final Map<String, Code> codes = new HashMap<>();     // what the login server remembers
    static final Map<String, Grant> access = new HashMap<>();
    static final Map<String, Refresh> refresh = new HashMap<>();

    static String token(int size) {
        byte[] random = new byte[size];
        new SecureRandom().nextBytes(random);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(random);
    }

    static String s256(String text) {
        try {
            return Base64.getUrlEncoder().withoutPadding().encodeToString(MessageDigest.getInstance("SHA-256").digest(text.getBytes()));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                 // every Java has SHA-256
        }
    }

    static Map<String, Object> newTokens(Grant grant) {
        String a = token(24), f = token(24);
        access.put(a, grant);
        refresh.put(f, new Refresh(grant));
        return Map.of("access_token", a, "token_type", "Bearer", "expires_in", 600, "refresh_token", f, "scope", grant.scope);
    }

    static void answer(HttpExchange request) throws IOException {
        URI uri = request.getRequestURI();
        switch (request.getRequestMethod() + " " + uri.getPath()) {
            case "GET /authorize" -> authorize(request, parse(uri.getRawQuery()));
            case "POST /token" -> swapToken(request, parse(new String(request.getRequestBody().readAllBytes())));
            default -> photos(request, uri.getPath());
        }
    }

    static void authorize(HttpExchange request, Map<String, String> q) throws IOException {     // the browser of Asha comes here, she is logged in and says yes
        Client client = clients.get(q.get("client_id"));
        //@ Compare the whole text. When it is wrong, do not redirect at all, but show an error.
        if (client == null || !client.redirectUris().contains(q.get("redirect_uri"))) {
            say(request, 400, Map.of("error", "unknown address, no redirect"));
            return;
        }
        String code = token(24);
        //@ The fingerprint is stored beside the code.
        codes.put(code, new Code(q.get("client_id"), q.get("redirect_uri"), q.get("code_challenge"), new Grant("asha", q.get("scope"))));
        request.getResponseHeaders().set("Location", q.get("redirect_uri") + "?" + form("code", code, "state", q.get("state")));
        request.sendResponseHeaders(302, -1);
        request.close();
    }

    static void photos(HttpExchange request, String path) throws IOException {                  // the photo server
        String bearer = Optional.ofNullable(request.getRequestHeaders().getFirst("Authorization")).orElse("");
        Grant grant = access.get(bearer.replaceFirst("^Bearer ", ""));
        if (grant == null || !grant.alive) {
            say(request, 401, Map.of("error", "invalid_token"));
        } else if (path.equals("/photos") && List.of(grant.scope.split(" ")).contains("photos.read")) {
            JsonObject body = new JsonObject();
            body.addProperty("photos of", grant.user);
            body.addProperty("files", 3);
            say(request, 200, body);
        } else {
            say(request, 403, Map.of("error", "insufficient_scope"));
        }
    }

    static void swapToken(HttpExchange request, Map<String, String> q) throws IOException {     // called by the server of the print shop
        if (q.get("grant_type").equals("authorization_code")) {
            Code c = codes.get(q.get("code"));
            //@ Two people have the same code. We do not know which one is honest, so both lose.
            if (c != null && c.used) {
                c.grant.alive = false;                          // a code came twice: somebody has a copy, so end everything
                refuse(request, "code used twice");
            } else if (c == null || !c.client.equals(q.get("client_id")) || !c.uri.equals(q.get("redirect_uri"))
                    //@ This is all of PKCE.
                    || !s256(q.get("code_verifier")).equals(c.challenge)) {
                refuse(request, "wrong verifier");
            } else {
                c.used = true;
                say(request, 200, newTokens(c.grant));
            }
            return;
        }
        Refresh f = refresh.get(q.get("refresh_token"));
        if (f == null || f.used || !f.grant.alive) {
            if (f != null) f.grant.alive = false;
            refuse(request, "refresh token used twice");
            return;
        }
        //@ A refresh token works once and is replaced by a new one. This is called rotation.
        f.used = true;
        say(request, 200, newTokens(f.grant));
    }

    static void refuse(HttpExchange request, String why) throws IOException {
        JsonObject body = new JsonObject();
        body.addProperty("error", "invalid_grant");
        body.addProperty("why", why);
        say(request, 400, body);
    }

    static void say(HttpExchange request, int status, Object body) throws IOException {
        byte[] text = JSON.toJson(body).getBytes();
        request.sendResponseHeaders(status, text.length);
        request.getResponseBody().write(text);
        request.close();
    }

    static String form(String... parts) {                       // name, value, name, value and so on
        var out = new StringBuilder();
        for (int i = 0; i < parts.length; i += 2) {
            out.append(i > 0 ? "&" : "").append(parts[i]).append("=").append(URLEncoder.encode(parts[i + 1], StandardCharsets.UTF_8));
        }
        return out.toString();
    }

    static Map<String, String> parse(String form) {
        return Arrays.stream(form.split("&")).map(part -> part.split("=", 2))
                .collect(Collectors.toMap(part -> part[0], part -> URLDecoder.decode(part[1], StandardCharsets.UTF_8)));
    }

    record Answer(int status, String text) {
        JsonObject json() { return JSON.fromJson(text, JsonObject.class); }

        String get(String name) { return json().get(name).getAsString(); }

        @Override public String toString() { return status + " " + text; }
    }

    static Answer call(String method, String path, String form, String token) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + path)).method(method, BodyPublishers.ofString(form));
        if (token != null) request.header("Authorization", "Bearer " + token);
        var answer = http.send(request.build(), BodyHandlers.ofString());
        return new Answer(answer.statusCode(), answer.headers().firstValue("Location").orElse(answer.body()));
    }

    record Journey(Answer answer, String code, String verifier) {}

    static Journey begin(String uri) throws IOException, InterruptedException {                 // the print shop sends the browser away
        String verifier = token(32), state = token(16);
        Answer answer = call("GET", "/authorize?" + form("response_type", "code", "client_id", "print-shop", "redirect_uri", uri,
                "scope", "photos.read", "state", state, "code_challenge", s256(verifier), "code_challenge_method", "S256"), "", null);
        if (answer.status() != 302) return new Journey(answer, null, null);
        var back = parse(URI.create(answer.text()).getRawQuery());
        //@ The return belongs to our journey.
        if (!state.equals(back.get("state"))) throw new IllegalStateException("this answer belongs to another browser");
        return new Journey(answer, back.get("code"), verifier);
    }

    static Answer swap(String code, String verifier) throws IOException, InterruptedException {
        return call("POST", "/token", form("grant_type", "authorization_code", "code", code, "code_verifier", verifier,
                "client_id", "print-shop", "redirect_uri", BACK), null);
    }

    static Answer again(Answer tokens) throws IOException, InterruptedException {
        return call("POST", "/token", form("grant_type", "refresh_token", "refresh_token", tokens.get("refresh_token")), null);
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::answer);
        server.start();

        System.out.println("the example of RFC 7636: " + s256("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"));
        Journey one = begin(BACK);
        System.out.println("1 back in the browser:   " + one.answer().status() + " with a code of " + one.code().length() + " characters");
        Answer t = swap(one.code(), one.verifier());
        System.out.println("2 code for tokens:       " + t.status() + " " + new TreeSet<>(t.json().keySet()));
        System.out.println("3 the photos:            " + call("GET", "/photos", "", t.get("access_token")));
        System.out.println("  the mails:             " + call("GET", "/mails", "", t.get("access_token")));
        Answer t2 = again(t);
        System.out.println("4 a fresh pair:          " + t2.status() + " | new refresh token: " + !t2.get("refresh_token").equals(t.get("refresh_token")));
        System.out.println("  the old one again:     " + again(t));
        System.out.println("  the photos now:        " + call("GET", "/photos", "", t2.get("access_token")));
        Journey two = begin(BACK);
        System.out.println("stolen code, no verifier: " + swap(two.code(), token(32)));
        System.out.println("a foreign address:        " + begin("https://evil.example/back").answer());
        server.stop(0);
    }
}
