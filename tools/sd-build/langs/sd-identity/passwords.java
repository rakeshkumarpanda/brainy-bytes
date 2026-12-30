//@note Bouncy Castle computes the raw hash, so hash and verify are written out here and put the text together. In a project take Argon2PasswordEncoder from Spring Security. It has these two methods and also upgradeEncoding, which does the work of needsRehash.
// Passwords in Argon2id: store, check, and move an old account to the stronger form when its owner logs in.
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.SecureRandom;
import java.util.Base64;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import org.bouncycastle.crypto.generators.Argon2BytesGenerator;
import org.bouncycastle.crypto.params.Argon2Parameters;

public class Main {
    record Costs(int memory, int rounds, int lanes) {
        @Override public String toString() { return "m=%d,t=%d,p=%d".formatted(memory, rounds, lanes); }

        static Costs parse(String text) {
            String[] numbers = text.replaceAll("[mtp]=", "").split(",");
            return new Costs(Integer.parseInt(numbers[0]), Integer.parseInt(numbers[1]), Integer.parseInt(numbers[2]));
        }
    }

    //@ The smallest costs that OWASP recommends. Raise them until a login takes as long as you can afford.
    static final Costs COSTS = new Costs(19 * 1024, 2, 1);                  // 19 MiB, two rounds, one lane
    static final Map<String, String> users = new HashMap<>();

    static byte[] argon2id(String password, byte[] salt, Costs costs) {
        var generator = new Argon2BytesGenerator();
        generator.init(new Argon2Parameters.Builder(Argon2Parameters.ARGON2_id).withSalt(salt)
                .withMemoryAsKB(costs.memory()).withIterations(costs.rounds()).withParallelism(costs.lanes()).build());
        byte[] result = new byte[32];
        generator.generateBytes(password.getBytes(), result);
        return result;
    }

    static String hash(String password, Costs costs) {
        byte[] salt = new byte[16];
        new SecureRandom().nextBytes(salt);
        var base64 = Base64.getEncoder().withoutPadding();
        return "$argon2id$v=19$" + costs + "$" + base64.encodeToString(salt) + "$" + base64.encodeToString(argon2id(password, salt, costs));
    }

    static boolean verify(String stored, String password) {
        String[] parts = stored.split("\\$");                               // empty, method, version, costs, salt, result
        byte[] salt = Base64.getDecoder().decode(parts[4]), result = Base64.getDecoder().decode(parts[5]);
        return MessageDigest.isEqual(result, argon2id(password, salt, Costs.parse(parts[3])));
    }

    static boolean needsRehash(String stored) {
        return stored.startsWith("sha1$") || !Costs.parse(stored.split("\\$")[3]).equals(COSTS);
    }

    static byte[] sha1(String text) throws NoSuchAlgorithmException {
        return MessageDigest.getInstance("SHA-1").digest(text.getBytes());
    }

    static boolean check(String name, String password) throws NoSuchAlgorithmException {
        String stored = users.get(name);
        boolean good = stored.startsWith("sha1$")
                //@ Compares without stopping at the first difference, so the time tells nothing.
                ? MessageDigest.isEqual(HexFormat.of().parseHex(stored.substring(5)), sha1(password))
                //@ Reads salt and costs from the stored text, hashes again and compares.
                : verify(stored, password);                                 // salt and costs stand inside the stored text
        if (good && needsRehash(stored)) {
            //@ The only moment in which an old entry can be made stronger.
            users.put(name, hash(password, COSTS));                         // now we know the password, so use the moment
            System.out.println("   " + name + ": moved to the new form");
        }
        return good;
    }

    public static void main(String[] args) throws NoSuchAlgorithmException {
        users.put("asha", "sha1$" + HexFormat.of().formatHex(sha1("tea-and-rain-7")));      // how this company stored it in 2009
        users.put("ben", hash("river-stone-42", new Costs(8 * 1024, 1, 1)));

        System.out.println("the parts of a stored password: " + List.of(hash("anything", COSTS).split("\\$")).subList(1, 4));
        String a = hash("same", COSTS), b = hash("same", COSTS);
        System.out.println("the same password twice gives the same text: " + a.equals(b) + " | both can be checked: " + verify(a, "same") + " " + verify(b, "same"));
        String[][] logins = {{"asha", "wrong"}, {"asha", "tea-and-rain-7"}, {"asha", "tea-and-rain-7"}, {"ben", "river-stone-42"}};
        for (String[] login : logins) {
            boolean good = check(login[0], login[1]);
            String stored = users.get(login[0]);
            System.out.println(login[0] + " -> " + good + " | stored as " + stored.split("\\$")[stored.startsWith("$") ? 1 : 0]);
        }

        long start = System.nanoTime();
        for (int i = 0; i < 200_000; i++) sha1("guess" + i);
        double fast = (System.nanoTime() - start) / 200_000.0;
        start = System.nanoTime();
        for (int i = 0; i < 10; i++) hash("guess", COSTS);
        double slow = (System.nanoTime() - start) / 10.0;
        System.out.println("Argon2id costs at least 10,000 times as much as SHA-1 here: " + (slow / fast > 10_000));
        System.out.println("and one login still takes less than half a second: " + (slow < 500_000_000));
    }
}
