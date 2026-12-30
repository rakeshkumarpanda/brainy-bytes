// 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
// Program "passport" in Java, from the Brainy Bytes System Design subject.
// Put the jar files of com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" passport.java (Java 21 or newer).

// Who is asking, on whose behalf, and for which service? A small letter that is rewritten at each step.
import com.google.gson.Gson;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class Main {
    record Letter(String from, String to, String user, List<String> scope, long exp) {}
    record Message(String body, String seal) {}

    static final Gson JSON = new Gson();
    static final Map<String, String> KEYS = Map.of("gateway", "g", "orders", "o", "prices", "p");      // one key for each sender, toys here
    static final Map<String, Set<String>> CALLERS = Map.of("orders", Set.of("gateway"), "prices", Set.of("orders"), "payments", Set.of("orders"));

    static String seal(String sender, String body) throws GeneralSecurityException {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(KEYS.get(sender).getBytes(), "HmacSHA256"));
        return HexFormat.of().formatHex(mac.doFinal(body.getBytes()));
    }

    static Message letter(String sender, String to, String user, List<String> scope, long now) throws GeneralSecurityException {
        String body = JSON.toJson(new Letter(sender, to, user, scope, now + 60));
        return new Message(body, seal(sender, body));
    }

    static String accept(String me, String needs, Message message, long now) throws GeneralSecurityException {
        Letter c = JSON.fromJson(message.body(), Letter.class);
        if (!MessageDigest.isEqual(message.seal().getBytes(), seal(c.from(), message.body()).getBytes())) return "refused: seal";
        if (!c.to().equals(me)) return "refused: written to " + c.to();
        if (!CALLERS.get(me).contains(c.from())) return "refused: " + c.from() + " may not call " + me;
        if (now >= c.exp()) return "refused: too old";
        if (!c.scope().contains(needs)) return "refused: no right for " + needs;
        return "ok, " + c.from() + " asks for " + c.user();
    }

    public static void main(String[] args) throws GeneralSecurityException {
        Message first = letter("gateway", "orders", "asha", List.of("orders.read", "pay"), 0);
        System.out.println("orders:               " + accept("orders", "orders.read", first, 1));
        Message second = letter("orders", "payments", "asha", List.of("pay"), 1);        // a new letter with fewer rights
        System.out.println("payments:             " + accept("payments", "pay", second, 2));
        System.out.println("the first one reused: " + accept("payments", "pay", first, 2));
        System.out.println("prices tries to pay:  " + accept("payments", "pay", letter("prices", "payments", "asha", List.of("pay"), 2), 3));
        System.out.println("a changed name:       " + accept("payments", "pay", new Message(second.body().replace("asha", "ben"), second.seal()), 3));
        System.out.println("two minutes later:    " + accept("payments", "pay", second, 121));
    }
}
