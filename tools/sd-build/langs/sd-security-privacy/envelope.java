//@note The encryption comes from the class Cipher of the standard library. AEADBadTagException says that the seal does not fit.
// Envelope encryption with real AES-256-GCM: a data key for each record, and a master key that stays in the safe.
import java.nio.ByteBuffer;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import javax.crypto.AEADBadTagException;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

public class Main {
    static final SecureRandom RANDOM = new SecureRandom();

    static byte[] random(int size) {
        var bytes = new byte[size];
        RANDOM.nextBytes(bytes);
        return bytes;
    }

    static Cipher aes(int mode, byte[] key, byte[] nonce, String label) throws GeneralSecurityException {
        var cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(mode, new SecretKeySpec(key, "AES"), new GCMParameterSpec(128, nonce));
        //@ The label is not secret, but it is sealed with the text.
        cipher.updateAAD(label.getBytes());
        return cipher;
    }

    static byte[] lock(byte[] key, byte[] text, String label) throws GeneralSecurityException {
        //@ A fresh random number for each locking. With GCM, using one twice under the same key destroys the protection.
        byte[] nonce = random(12);                                       // never the same number twice for one key
        byte[] sealed = aes(Cipher.ENCRYPT_MODE, key, nonce, label).doFinal(text);
        return ByteBuffer.allocate(12 + sealed.length).put(nonce).put(sealed).array();
    }

    static byte[] unlock(byte[] key, byte[] box, String label) throws GeneralSecurityException {
        byte[] nonce = Arrays.copyOf(box, 12);
        return aes(Cipher.DECRYPT_MODE, key, nonce, label).doFinal(box, 12, box.length - 12);
    }

    record Wrapped(int version, byte[] box) {}

    record DataKey(byte[] key, Wrapped wrapped) {}

    record Opened(String who, String what) {}

    /** Stands for a key service. The master keys are never given out. */
    static class Safe {
        private final Map<Integer, byte[]> masters = new HashMap<>(Map.of(1, random(32)));
        private int current = 1;
        final List<Opened> log = new ArrayList<>();

        private Wrapped wrap(byte[] key, String label) throws GeneralSecurityException {
            return new Wrapped(current, lock(masters.get(current), key, label));
        }

        DataKey newDataKey(String label) throws GeneralSecurityException {
            byte[] key = random(32);
            //@ The caller gets the key open for use at once, and locked for storing.
            return new DataKey(key, wrap(key, label));
        }

        byte[] open(Wrapped wrapped, String label, String who) throws GeneralSecurityException {
            //@ Every opening is written down with the name of the caller.
            log.add(new Opened(who, label));
            return unlock(masters.get(wrapped.version()), wrapped.box(), label);
        }

        void rotate() {
            masters.put(++current, random(32));
        }

        Wrapped rewrap(Wrapped wrapped, String label) throws GeneralSecurityException {
            //@ The small key is opened and locked again inside the safe.
            return wrap(unlock(masters.get(wrapped.version()), wrapped.box(), label), label);
        }

        void forget(int version) {
            masters.remove(version);
        }
    }

    record Row(Wrapped wrapped, byte[] box) {}

    static final Safe SAFE = new Safe();
    static final Map<String, Row> TABLE = new LinkedHashMap<>();

    static void save(String name, String text) throws GeneralSecurityException {
        var data = SAFE.newDataKey(name);                                // the name ties the box to its place in the table
        TABLE.put(name, new Row(data.wrapped(), lock(data.key(), text.getBytes(), name)));
    }

    static String read(String name, String who) throws GeneralSecurityException {
        var row = TABLE.get(name);
        return new String(unlock(SAFE.open(row.wrapped(), name, who), row.box(), name));
    }

    public static void main(String[] args) throws GeneralSecurityException {
        save("asha", "12 Lake Road, Pune");
        save("ben", "4 Hill Street, Leeds");
        System.out.println("read by the app:    " + read("asha", "shop"));
        var good = TABLE.get("asha");
        boolean visible = new String(good.box()).contains("Lake");
        System.out.println("seen by a thief:    " + (visible ? "the address is visible" : "only noise") + " (" + good.box().length + " bytes)");

        //@ Two valid boxes change places.
        TABLE.put("asha", TABLE.get("ben"));                             // somebody with write access swaps two rows
        try {
            System.out.println("after a swap:       " + read("asha", "shop"));
        } catch (AEADBadTagException e) {
            System.out.println("after a swap:       refused, the box does not belong to this row");
        }
        TABLE.put("asha", good);

        for (int i = 0; i < 1000; i++) save("customer " + i, "x".repeat(5000));
        var before = new HashMap<String, byte[]>();
        TABLE.forEach((name, row) -> before.put(name, row.box()));
        SAFE.rotate();
        for (var entry : TABLE.entrySet()) {
            var row = entry.getValue();
            //@ Only the small keys pass through the safe. The data is not touched.
            entry.setValue(new Row(SAFE.rewrap(row.wrapped(), entry.getKey()), row.box()));
        }
        //@ If anything still needed the old master key, it would now be lost.
        SAFE.forget(1);                                                  // the old master key is gone
        boolean changed = TABLE.entrySet().stream().anyMatch(e -> !Arrays.equals(before.get(e.getKey()), e.getValue().box()));
        System.out.println("new master key:     " + TABLE.size() + " small keys wrapped again, data changed: " + changed);
        System.out.println("still readable:     " + read("ben", "support desk"));
        System.out.println("who opened what:    " + SAFE.log);
    }
}
