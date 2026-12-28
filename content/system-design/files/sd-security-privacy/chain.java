// 7.8 Security and privacy architecture
// Program "chain" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of com.google.code.gson:gson (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" chain.java (Java 21 or newer).

// The live system accepts an image only with a signed note that names exactly this image, this source and our build server.
import com.google.gson.Gson;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.MessageDigest;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.Signature;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;

public class Main {
    static String finger(String data) throws GeneralSecurityException {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data.getBytes()));
    }

    static KeyPair newKeys() throws GeneralSecurityException {
        return KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
    }

    record Note(String image, String repository, String branch, String builder) {}

    record Delivery(String image, String note, byte[] signature) {}

    static final Map<String, String> LOCK = new HashMap<>();             // written when we last read a library

    static Delivery build(String source, Map<String, String> libraries, PrivateKey key) throws GeneralSecurityException {
        String image = source;
        for (var library : libraries.entrySet()) {
            if (!finger(library.getValue()).equals(LOCK.get(library.getKey()))) {
                throw new IllegalArgumentException("library " + library.getKey() + " has another fingerprint than the list");
            }
            image += "\n" + library.getValue();
        }
        String note = new Gson().toJson(new Note(finger(image), "tea-shop", "main", "build-server"));
        var signer = Signature.getInstance("Ed25519");
        signer.initSign(key);
        signer.update(note.getBytes());
        return new Delivery(image, note, signer.sign());
    }

    static String admit(Delivery delivery, PublicKey trusted) throws GeneralSecurityException {
        var checker = Signature.getInstance("Ed25519");
        checker.initVerify(trusted);
        checker.update(delivery.note().getBytes());
        if (!checker.verify(delivery.signature())) return "refused: the note was not signed by our build server";
        var says = new Gson().fromJson(delivery.note(), Note.class);
        if (!says.image().equals(finger(delivery.image()))) return "refused: the note belongs to another image";
        if (!says.repository().equals("tea-shop") || !says.branch().equals("main")) return "refused: built from another source";
        return "started";
    }

    public static void main(String[] args) throws GeneralSecurityException {
        LOCK.put("tea-lib 2.1", finger("def brew(): return 'tea'"));
        var keys = newKeys();
        PrivateKey buildKey = keys.getPrivate();                         // only the build server has it
        PublicKey trusted = keys.getPublic();                            // the live system knows this half

        var library = Map.of("tea-lib 2.1", "def brew(): return 'tea'");
        var ours = build("print(brew())", library, buildKey);
        System.out.println("our image:               " + admit(ours, trusted));
        String changed = ours.image() + "\nprint('hello')";
        System.out.println("changed in the registry: " + admit(new Delivery(changed, ours.note(), ours.signature()), trusted));
        PrivateKey laptop = newKeys().getPrivate();
        System.out.println("built on a laptop:       " + admit(build("print(brew())", library, laptop), trusted));
        String edited = ours.note().replace(finger(ours.image()), finger(changed));
        System.out.println("note edited by hand:     " + admit(new Delivery(changed, edited, ours.signature()), trusted));
        try {
            build("print(brew())", Map.of("tea-lib 2.1", "def brew(): return 'tea with a surprise'"), buildKey);
        } catch (IllegalArgumentException e) {
            System.out.println("library replaced:        build stopped, " + e.getMessage());
        }
    }
}
