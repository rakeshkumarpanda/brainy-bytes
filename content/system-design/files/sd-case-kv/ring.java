// 8.11 Design a distributed key value store
// Program "ring" in Java, from the Brainy Bytes System Design subject.
// Run it with java ring.java (Java 21 or newer).

// Six machines share 96 equal pieces of the ring. Who holds which key, and what moves when a seventh machine comes?
import java.math.BigInteger;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.StringJoiner;

public class Main {
    static final int PIECES = 96, N = 3;
    static final List<String> NAMES = List.of("A", "B", "C", "D", "E", "F");
    static final List<String> owner = new ArrayList<>();

    static int piece(String key) throws NoSuchAlgorithmException {
        byte[] md5 = MessageDigest.getInstance("MD5").digest(key.getBytes());
        return new BigInteger(1, md5).mod(BigInteger.valueOf(PIECES)).intValue();
    }

    static List<String> homes(int p) {                               // walk clockwise until three DIFFERENT machines are found
        List<String> found = new ArrayList<>();
        for (; found.size() < N; p++) {
            String name = owner.get(p % PIECES);
            if (!found.contains(name)) found.add(name);
        }
        return found;
    }

    public static void main(String[] args) throws NoSuchAlgorithmException {
        for (int p = 0; p < PIECES; p++) owner.add(NAMES.get(p % 6));     // every machine starts with 16 pieces

        for (String key : List.of("cart:mia", "cart:tom", "cart:ana")) {
            System.out.println(key + " is in piece " + piece(key) + " with copies on " + homes(piece(key)));
        }

        for (int i = 0; i < PIECES / 7; i++) {                       // G takes one piece in turn from each of the others
            String giver = NAMES.get(i % 6);
            int p = i * 7;
            while (!owner.get(p % PIECES).equals(giver)) p++;
            owner.set(p % PIECES, "G");
        }
        var counts = new StringJoiner(", ", "{", "}");
        for (String name : NAMES) counts.add(name + ": " + Collections.frequency(owner, name));
        int moved = Collections.frequency(owner, "G");
        System.out.println("pieces now: " + counts.add("G: " + moved));
        System.out.println("the first copy moved for " + Math.round(100.0 * moved / PIECES) + " percent of the keys");
    }
}
