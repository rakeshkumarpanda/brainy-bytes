// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "salt" in Java, from the Brainy Bytes System Design subject.
// Run it with java salt.java (Java 21 or newer).

// Three users, two of them with the same password. What does somebody see who gets hold of the table?
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Set;

public class Main {
    record User(String name, String password, String salt) {}

    static String digest(String text) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(text.getBytes());
            return HexFormat.of().formatHex(hash).substring(0, 12);         // shortened, so that it fits on the page
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                             // every Java has SHA-256
        }
    }

    public static void main(String[] args) {
        List<User> people = List.of(                                        // salts are random in real life, and much longer
                new User("asha", "tea-and-rain-7", "9f31"),
                new User("ben", "sunshine", "c07a"),
                new User("carl", "sunshine", "51de"));

        System.out.println("without a salt");
        for (User user : people) System.out.printf("  %-5s %s%n", user.name(), digest(user.password()));

        Set<String> ready = new HashSet<>();                                // computed once, years ago
        for (String common : List.of("123456", "password", "sunshine")) ready.add(digest(common));
        var open = people.stream().filter(user -> ready.contains(digest(user.password()))).map(User::name).toList();
        System.out.println("  one ready list opens: " + open);

        System.out.println("with a salt");
        for (User user : people) System.out.printf("  %-5s %s %s%n", user.name(), user.salt(), digest(user.salt() + user.password()));
        open = people.stream().filter(user -> ready.contains(digest(user.salt() + user.password()))).map(User::name).toList();
        System.out.println("  the ready list opens: " + open);

        System.out.println("one letter changed: " + digest("sunshine") + " and " + digest("sunshinf"));
    }
}
