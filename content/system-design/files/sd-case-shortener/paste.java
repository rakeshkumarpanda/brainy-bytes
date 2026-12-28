// 8.1 URL shortener and pastebin
// Program "paste" in Java, from the Brainy Bytes System Design subject.
// Run it with java paste.java (Java 21 or newer).

// A tiny pastebin. The text lies under the hash of its content, and the small row holds the rest.
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.stream.Collectors;

public class Main {
    record Row(String text, Integer until) {                    // until is null for a paste that stays
        boolean expired(int now) {
            return until != null && now >= until;
        }
    }

    static final Map<String, String> texts = new HashMap<>();   // stands for the object store
    static final Map<String, Row> rows = new HashMap<>();       // stands for the database

    static String save(String code, String text, int now, Integer days) throws NoSuchAlgorithmException {
        byte[] hash = MessageDigest.getInstance("SHA-256").digest(text.getBytes());
        String name = HexFormat.of().formatHex(hash).substring(0, 12);
        boolean isNew = texts.put(name, text) == null;          // the same text twice is stored once
        rows.put(code, new Row(name, days == null ? null : now + days));
        return isNew ? "stored" : "known already";
    }

    static String read(String code, int now) {
        Row row = rows.get(code);
        if (row == null) return "404 never existed";
        if (row.expired(now)) return "410 has expired";
        return "200 " + texts.get(row.text());
    }

    static void clean(int now) {
        rows.values().removeIf(row -> row.expired(now));
        var used = rows.values().stream().map(Row::text).collect(Collectors.toSet());
        texts.keySet().removeIf(name -> !used.contains(name));
    }

    public static void main(String[] args) throws NoSuchAlgorithmException {
        System.out.println("aB3: " + save("aB3", "print('hello')", 0, 1));
        System.out.println("kP9: " + save("kP9", "print('hello')", 0, null));
        System.out.println("day 0: " + read("aB3", 0) + " | " + read("kP9", 0) + " | texts: " + texts.size());
        System.out.println("day 1: " + read("aB3", 1) + " | rows: " + rows.size());
        clean(1);
        System.out.println("after cleaning: " + read("aB3", 1) + " | " + read("kP9", 1) + " | rows: " + rows.size() + " texts: " + texts.size());
    }
}
