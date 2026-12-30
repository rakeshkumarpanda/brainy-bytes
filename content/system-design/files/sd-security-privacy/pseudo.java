// 7.8 Security and privacy architecture
// Program "pseudo" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java pseudo.java (Java 21 or newer).

// Is a hashed phone number still a phone number? And what does a secret key change?
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.HexFormat;
import java.util.List;
import java.util.regex.Pattern;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class Main {
    static String shortHex(byte[] hash) {
        return HexFormat.of().formatHex(hash).substring(0, 16);
    }

    static String plainHash(String phone) throws GeneralSecurityException {
        return shortHex(MessageDigest.getInstance("SHA-256").digest(phone.getBytes()));
    }

    static final byte[] KEY = new byte[32];                              // kept in the key service, not beside the data

    static String token(String phone, String purpose) throws GeneralSecurityException {
        var mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(KEY, "HmacSHA256"));
        return shortHex(mac.doFinal((purpose + ":" + phone).getBytes()));
    }

    /** Tries all possible endings of the number until the hash is the wanted one. Returns null if none fits. */
    static String search(String wanted) throws GeneralSecurityException {
        for (int i = 0; i < 100_000; i++) {
            String phone = "+91 98765 %05d".formatted(i);
            if (plainHash(phone).equals(wanted)) return phone;
        }
        return null;
    }

    record Rule(Pattern pattern, String name) {}

    static final List<Rule> RULES = List.of(
            new Rule(Pattern.compile("[\\w.+-]+@[\\w-]+\\.[\\w.]+"), "<email>"),
            new Rule(Pattern.compile("\\+\\d[\\d ]{8,}\\d"), "<phone>"));

    static String clean(String line) {
        for (var rule : RULES) line = rule.pattern().matcher(line).replaceAll(rule.name());
        return line;
    }

    public static void main(String[] args) throws GeneralSecurityException {
        new SecureRandom().nextBytes(KEY);
        String customer = "+91 98765 43210";
        long start = System.nanoTime();
        String found = search(plainHash(customer));
        System.out.println("plain hash, last five digits unknown: found again: " + customer.equals(found)
                + " | under one second: " + (System.nanoTime() - start < 1_000_000_000));
        System.out.println("with a secret key, the same search finds it: " + (search(token(customer, "stats")) != null));
        System.out.println("same person, same purpose, same token: " + token(customer, "stats").equals(token(customer, "stats")));
        System.out.println("same person, two purposes, same token: " + token(customer, "stats").equals(token(customer, "support")));

        for (String line : List.of("order 17 paid by asha@mail.example", "call +91 98765 43210 about order 17",
                "note: Asha lives above the bakery")) {
            System.out.println("log: " + clean(line));
        }
    }
}
