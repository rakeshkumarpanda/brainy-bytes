// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "passkey" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" passkey.java (Java 21 or newer).

// A passkey in small: the device signs a random challenge together with the address of the page. The server keeps no secret.
import com.google.gson.Gson;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.PublicKey;
import java.security.SecureRandom;
import java.security.Signature;
import java.security.spec.ECGenParameterSpec;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.Map;
import java.util.Set;

public class Main {
    static final Gson JSON = new Gson();
    static final String ES256 = "SHA256withECDSA";

    record Said(String challenge, String origin) {}
    record Answer(byte[] said, byte[] signature) {}

    static class Device {                                       // the phone and its browser
        private final Map<String, KeyPair> keys = new HashMap<>();

        PublicKey register(String site) throws GeneralSecurityException {
            var generator = KeyPairGenerator.getInstance("EC");
            generator.initialize(new ECGenParameterSpec("secp256r1"));
            keys.put(site, generator.generateKeyPair());
            return keys.get(site).getPublic();                  // only the public half leaves the device
        }

        Answer sign(String page, String challenge) throws GeneralSecurityException {
            KeyPair pair = keys.get(page.replaceFirst("^https://", ""));
            if (pair == null) return null;                      // there is no key for this address
            byte[] said = JSON.toJson(new Said(challenge, page)).getBytes();
            Signature signer = Signature.getInstance(ES256);
            signer.initSign(pair.getPrivate());
            signer.update(said);
            return new Answer(said, signer.sign());
        }
    }

    static class Server {
        static final String PAGE = "https://shop.example";
        final Map<String, PublicKey> publicKeys = new HashMap<>();
        private final Set<String> open = new HashSet<>();

        String challenge() {
            byte[] random = new byte[16];
            new SecureRandom().nextBytes(random);
            String c = HexFormat.of().formatHex(random);
            open.add(c);
            return c;
        }

        String login(String name, Answer answer) throws GeneralSecurityException {
            if (answer == null) return "no key for this page";
            Signature checker = Signature.getInstance(ES256);
            checker.initVerify(publicKeys.get(name));
            checker.update(answer.said());
            if (!checker.verify(answer.signature())) return "refused: signature";
            Said said = JSON.fromJson(new String(answer.said()), Said.class);
            if (!said.origin().equals(PAGE)) return "refused: signed for " + said.origin();
            if (!open.remove(said.challenge())) return "refused: challenge unknown or used";
            return "welcome " + name;
        }
    }

    public static void main(String[] args) throws GeneralSecurityException {
        var shop = new Server();
        Device phone = new Device(), other = new Device();
        shop.publicKeys.put("asha", phone.register("shop.example"));
        other.register("shop.example");

        Answer answer = phone.sign("https://shop.example", shop.challenge());
        System.out.println("her phone:                  " + shop.login("asha", answer));
        System.out.println("the same answer once more:  " + shop.login("asha", answer));
        System.out.println("another phone:              " + shop.login("asha", other.sign("https://shop.example", shop.challenge())));
        System.out.println("on a page that looks alike: " + shop.login("asha", phone.sign("https://sh0p.example", shop.challenge())));
    }
}
