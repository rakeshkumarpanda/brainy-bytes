//@note The hash and the signature come from the package java.security, and Gson writes and reads the note.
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

    //@ The lock file: the content that we have once looked at.
    static final Map<String, String> LOCK = new HashMap<>();             // written when we last read a library

    static Delivery build(String source, Map<String, String> libraries, PrivateKey key) throws GeneralSecurityException {
        String image = source;
        //@ Before anything is built, the ingredients are compared.
        for (var library : libraries.entrySet()) {
            if (!finger(library.getValue()).equals(LOCK.get(library.getKey()))) {
                throw new IllegalArgumentException("library " + library.getKey() + " has another fingerprint than the list");
            }
            image += "\n" + library.getValue();
        }
        //@ What was built, from which source, by whom.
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
        //@ First: is the note itself genuine.
        if (!checker.verify(delivery.signature())) return "refused: the note was not signed by our build server";
        var says = new Gson().fromJson(delivery.note(), Note.class);
        //@ Then: does it belong to exactly this image.
        if (!says.image().equals(finger(delivery.image()))) return "refused: the note belongs to another image";
        //@ Last: do we want programs from this source.
        if (!says.repository().equals("tea-shop") || !says.branch().equals("main")) return "refused: built from another source";
        return "started";
    }

    public static void main(String[] args) throws GeneralSecurityException {
        LOCK.put("tea-lib 2.1", finger("def brew(): return 'tea'"));
        //@ In real life this key lives in a key service, and nobody can read it, not even the build.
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
        //@ The changed note no longer fits the signature.
        String edited = ours.note().replace(finger(ours.image()), finger(changed));
        System.out.println("note edited by hand:     " + admit(new Delivery(changed, edited, ours.signature()), trusted));
        try {
            build("print(brew())", Map.of("tea-lib 2.1", "def brew(): return 'tea with a surprise'"), buildKey);
        } catch (IllegalArgumentException e) {
            System.out.println("library replaced:        build stopped, " + e.getMessage());
        }
    }
}
