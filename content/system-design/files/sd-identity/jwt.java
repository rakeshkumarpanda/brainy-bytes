// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "jwt" in Java, from the Brainy Bytes System Design subject.
// Put the jar files of com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" jwt.java (Java 21 or newer).

// A signed token by hand. Anybody can read it, but nobody without the key can change it.
import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.Base64;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class Main {
    record Claims(String iss, String aud, String sub, long exp) {}

    static final Gson JSON = new Gson();
    static final byte[] KEY = "a long random secret that only the server knows".getBytes();

    static String b64(byte[] data) {
        return Base64.getUrlEncoder().withoutPadding().encodeToString(data);
    }

    static String unb64(String text) {
        return new String(Base64.getUrlDecoder().decode(text));
    }

    static String seal(String text) throws GeneralSecurityException {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(KEY, "HmacSHA256"));
        return b64(mac.doFinal(text.getBytes()));
    }

    static String sign(Claims claims) throws GeneralSecurityException {
        String body = b64("{\"alg\":\"HS256\",\"typ\":\"JWT\"}".getBytes()) + "." + b64(JSON.toJson(claims).getBytes());
        return body + "." + seal(body);
    }

    static String check(String token, long now, String issuer, String audience) throws GeneralSecurityException {
        String[] parts = token.split("\\.", -1);
        String method = JSON.fromJson(unb64(parts[0]), JsonObject.class).get("alg").getAsString();
        if (!method.equals("HS256")) return "refused: method";              // we decide the method, not the token
        if (!MessageDigest.isEqual(parts[2].getBytes(), seal(parts[0] + "." + parts[1]).getBytes())) return "refused: seal";
        Claims c = JSON.fromJson(unb64(parts[1]), Claims.class);            // only now do we believe the content
        if (!c.iss().equals(issuer) || !c.aud().equals(audience)) return "refused: not from there or not for us";
        if (now >= c.exp()) return "refused: too old";
        return "welcome " + c.sub();
    }

    static void test(String what, String token, long now, String audience) throws GeneralSecurityException {
        System.out.printf("%-18s %s%n", what, check(token, now, "login.shop", audience));
    }

    public static void main(String[] args) throws GeneralSecurityException {
        String token = sign(new Claims("login.shop", "orders", "asha", 1600));
        String[] parts = token.split("\\.");
        System.out.println("three parts of " + parts[0].length() + " " + parts[1].length() + " " + parts[2].length() + " characters");
        System.out.println("anybody can read: " + unb64(parts[1]));

        String changed = b64(unb64(parts[1]).replace("asha", "root").getBytes());
        String unsigned = b64("{\"alg\":\"none\"}".getBytes()) + "." + changed + ".";
        test("as it is", token, 1000, "orders");
        test("changed name", parts[0] + "." + changed + "." + parts[2], 1000, "orders");
        test("without a seal", unsigned, 1000, "orders");
        test("at another service", token, 1000, "payments");
        test("later", token, 1700, "orders");
    }
}
