// 7.3 Changing code and settings safely
// Program "flags" in Java, from the Brainy Bytes System Design subject.
// Run it with java flags.java (Java 21 or newer).

// Who gets the new checkout? The same person must get the same answer each time, on every server.
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

public class Main {
    static final List<String> USERS = IntStream.rangeClosed(1, 2000).mapToObj(i -> "u" + i).toList();

    static int bucket(String flag, String user) {                    // a number from 0 to 99 that never changes
        try {
            var sha256 = MessageDigest.getInstance("SHA-256");
            byte[] hash = sha256.digest((flag + ":" + user).getBytes(StandardCharsets.UTF_8));
            return new BigInteger(1, hash).mod(BigInteger.valueOf(100)).intValue();       // 1 means: not negative
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                      // every Java has SHA-256
        }
    }

    static boolean isOn(String flag, String user, int percent) {
        return bucket(flag, user) < percent;
    }

    static Set<String> group(String flag, int percent) {
        return USERS.stream().filter(u -> isOn(flag, u, percent)).collect(Collectors.toSet());
    }

    static int inBoth(Set<String> a, Set<String> b) {
        var both = new HashSet<>(a);
        both.retainAll(b);
        return both.size();
    }

    public static void main(String[] args) {
        System.out.println("buckets for new-checkout: " + USERS.stream().limit(5)
                .map(u -> u + ": " + bucket("new-checkout", u)).collect(Collectors.joining(", ", "{", "}")));

        Set<String> before = Set.of();
        for (int percent : new int[] {1, 5, 25, 100, 0}) {
            var now = group("new-checkout", percent);
            int lost = before.size() - inBoth(before, now);
            System.out.printf("%3d percent: %4d users on, %4d of the earlier ones lost it%n", percent, now.size(), lost);
            before = now;
        }

        var a = group("new-checkout", 5);
        var b = group("new-search", 5);
        System.out.println("in both 5 percent groups, name of the flag in the hash: " + inBoth(a, b));
        var c = group("", 5);
        var d = group("", 5);
        System.out.println("in both 5 percent groups, only the user in the hash   : " + inBoth(c, d));
    }
}
