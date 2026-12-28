//@note Each question and each answer is a record, and Gson turns it into JSON and back. A list of hashes goes to Postgres as an array, made with createArrayOf. The handler is synchronized, so the requests share the one connection to Postgres one after the other.
// Two laptops share a folder. The server keeps blocks by their fingerprint, and a list of files with numbers.
import com.google.gson.Gson;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpRequest.BodyPublishers;
import java.net.http.HttpResponse.BodyHandlers;
import java.security.MessageDigest;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.TreeMap;

public class Main {
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601")), BLOCK = 4096;
    static final Gson JSON = new Gson();
    static final HttpClient HTTP = HttpClient.newHttpClient();
    static Connection db;

    record Commit(String path, List<String> blocks, long parent) {}
    record Answer(List<String> need, long number, boolean conflict) {}
    record Change(String path, long number, List<String> blocks) {}

    static String sha256(byte[] data) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));
    }

    /** Fills the question marks of a statement, from the left to the right. */
    static PreparedStatement sql(String text, Object... values) throws SQLException {
        PreparedStatement statement = db.prepareStatement(text);
        for (int i = 0; i < values.length; i++) {
            Object value = values[i] instanceof List<?> list ? db.createArrayOf("text", list.toArray()) : values[i];
            statement.setObject(i + 1, value);
        }
        return statement;
    }

    static Answer commit(String path, List<String> blocks, long parent) throws SQLException {
        Set<String> need = new LinkedHashSet<>(blocks);
        //@ Which blocks do we have already. Never ask for a block twice.
        try (var find = sql("SELECT hash FROM block WHERE hash = ANY(?)", blocks); var rows = find.executeQuery()) {
            while (rows.next()) need.remove(rows.getString("hash"));
        }
        //@ The answer that saves the line: only these are missing.
        if (!need.isEmpty()) return new Answer(List.copyOf(need), 0, false);
        try (var change = parent == 0                                     // a new file
                ? sql("INSERT INTO file VALUES (?, nextval('journal'), ?) ON CONFLICT DO NOTHING RETURNING number", path, blocks)
                //@ The change is made only if the version is still the one that the laptop began with.
                : sql("UPDATE file SET blocks = ?, number = nextval('journal') WHERE path = ? AND number = ? RETURNING number", blocks, path, parent);
                var row = change.executeQuery()) {
            return row.next() ? new Answer(null, row.getLong("number"), false) : new Answer(null, 0, true);
        }
    }

    static List<Change> changes(long after) throws SQLException {
        List<Change> found = new ArrayList<>();
        //@ All that a returning laptop needs: everything after the last number it has seen.
        try (var find = sql("SELECT path, number, blocks FROM file WHERE number > ? ORDER BY number", after); var rows = find.executeQuery()) {
            while (rows.next()) {
                found.add(new Change(rows.getString("path"), rows.getLong("number"), List.of((String[]) rows.getArray("blocks").getArray())));
            }
        }
        return found;
    }

    static byte[] answer(String path, byte[] data) throws Exception {
        if (path.equals("/commit")) {
            Commit c = JSON.fromJson(new String(data), Commit.class);
            return JSON.toJson(commit(c.path(), c.blocks(), c.parent())).getBytes();
        }
        if (path.equals("/changes")) return JSON.toJson(changes(Long.parseLong(new String(data)))).getBytes();
        if (path.equals("/block")) {
            try (var keep = sql("INSERT INTO block VALUES (?, ?) ON CONFLICT DO NOTHING", sha256(data), data)) {
                keep.executeUpdate();
            }
            return "{}".getBytes();
        }
        try (var find = sql("SELECT data FROM block WHERE hash = ?", path.substring("/block/".length())); var row = find.executeQuery()) {
            row.next();
            return row.getBytes("data");
        }
    }

    static synchronized void handle(HttpExchange exchange) throws IOException {
        int status = 200;
        byte[] body;
        try {
            body = answer(exchange.getRequestURI().getPath(), exchange.getRequestBody().readAllBytes());
        } catch (Exception e) {
            status = 500;
            body = e.toString().getBytes();
        }
        exchange.sendResponseHeaders(status, body.length);
        exchange.getResponseBody().write(body);
        exchange.close();
    }

    static byte[] call(String path, byte[] data) throws IOException, InterruptedException {
        var request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + PORT + path)).POST(BodyPublishers.ofByteArray(data)).build();
        var answer = HTTP.send(request, BodyHandlers.ofByteArray());
        if (answer.statusCode() != 200) throw new IOException(new String(answer.body()));
        return answer.body();
    }

    static <T> T ask(String path, Object question, Class<T> type) throws IOException, InterruptedException {
        return JSON.fromJson(new String(call(path, JSON.toJson(question).getBytes())), type);
    }

    static class Laptop {
        final String name;
        final Map<String, byte[]> disk = new TreeMap<>();
        final Map<String, Long> synced = new HashMap<>();                 // path -> the version that both sides agreed on
        final Map<String, byte[]> store = new HashMap<>();                // hash -> block
        long seen = 0;

        Laptop(String name) {
            this.name = name;
        }

        List<String> cut(String path) throws Exception {
            byte[] data = disk.get(path);
            List<String> hashes = new ArrayList<>();
            for (int i = 0; i < data.length; i += BLOCK) {
                byte[] part = Arrays.copyOfRange(data, i, Math.min(i + BLOCK, data.length));
                String hash = sha256(part);
                store.put(hash, part);
                hashes.add(hash);
            }
            return hashes;
        }

        void up(String path) throws Exception {
            var question = new Commit(path, cut(path), synced.getOrDefault(path, 0L));
            int sent = 0;
            Answer answer = ask("/commit", question, Answer.class);
            while (answer.need() != null) {
                for (String hash : answer.need()) {
                    call("/block", store.get(hash));
                    sent++;
                }
                answer = ask("/commit", question, Answer.class);
            }
            if (answer.conflict()) {
                //@ Conflict: keep both. Our own version gets another name.
                String copy = path.replace(".", " (copy of " + name + ").");
                disk.put(copy, disk.remove(path));
                System.out.println("  " + name + ": somebody was faster, my version becomes '" + copy + "'");
                up(copy);
                return;
            }
            synced.put(path, answer.number());
            System.out.printf("  %s up   %s: %d blocks, %d sent, number %d%n", name, path, question.blocks().size(), sent, answer.number());
        }

        void down() throws Exception {
            for (Change change : ask("/changes", seen, Change[].class)) {
                String path = change.path();
                seen = change.number();
                if (synced.getOrDefault(path, 0L) == seen) continue;
                int fetched = 0, length = 0;
                for (String hash : change.blocks()) {
                    //@ Fetch only blocks that this laptop does not have, from whatever file they come.
                    if (!store.containsKey(hash)) {
                        store.put(hash, call("/block/" + hash, new byte[0]));
                        fetched++;
                    }
                    length += store.get(hash).length;
                }
                byte[] data = new byte[length];
                int at = 0;
                for (String hash : change.blocks()) {
                    byte[] part = store.get(hash);
                    System.arraycopy(part, 0, data, at, part.length);
                    at += part.length;
                }
                disk.put(path, data);
                synced.put(path, seen);
                System.out.printf("  %s down %s: %d blocks fetched, number %d%n", name, path, fetched, seen);
            }
        }
    }

    static byte[] join(byte[] a, byte[] b) {
        byte[] both = Arrays.copyOf(a, a.length + b.length);
        System.arraycopy(b, 0, both, a.length, b.length);
        return both;
    }

    static boolean same(Map<String, byte[]> a, Map<String, byte[]> b) {
        return a.keySet().equals(b.keySet()) && a.keySet().stream().allMatch(path -> Arrays.equals(a.get(path), b.get(path)));
    }

    public static void main(String[] args) throws Exception {
        db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
        try (var setup = db.createStatement()) {
            setup.execute("CREATE TABLE block (hash text PRIMARY KEY, data bytea NOT NULL)");
            setup.execute("CREATE TABLE file (path text PRIMARY KEY, number bigint NOT NULL, blocks text[] NOT NULL)");
            setup.execute("CREATE SEQUENCE journal");
        }
        var server = HttpServer.create(new InetSocketAddress("127.0.0.1", PORT), 0);
        server.createContext("/", Main::handle);
        server.start();
        Laptop asha = new Laptop("asha"), bela = new Laptop("bela");
        byte[] text = new byte[40_000];
        new Random(7).nextBytes(text);

        System.out.println("a new file");
        asha.disk.put("plan.doc", text.clone());
        asha.up("plan.doc");
        bela.down();
        System.out.println("one word changed");
        System.arraycopy("hello".getBytes(), 0, text, 9000, 5);
        asha.disk.put("plan.doc", text.clone());
        asha.up("plan.doc");
        bela.down();
        System.out.println("a copy of the file");
        bela.disk.put("old.doc", bela.disk.get("plan.doc"));
        bela.up("old.doc");
        System.out.println("both change it while they are offline");
        asha.disk.put("plan.doc", join(text, "from asha".getBytes()));
        bela.disk.put("plan.doc", join(text, "from bela".getBytes()));
        asha.up("plan.doc");
        bela.up("plan.doc");
        bela.down();
        asha.down();
        System.out.println("  equal: " + same(asha.disk, bela.disk) + " " + asha.disk.keySet());
        System.out.println("one letter put in at the front");
        asha.disk.put("plan.doc", join("X".getBytes(), asha.disk.get("plan.doc")));
        asha.up("plan.doc");
        server.stop(0);
        db.close();
    }
}
