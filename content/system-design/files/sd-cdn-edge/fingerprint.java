// 2.3 CDNs and the edge
// Program "fingerprint" in Java, from the Brainy Bytes System Design subject.
// Run it with java fingerprint.java (Java 21 or newer).

// A file name that contains a hash of the content. New content, new name.
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

public class Main {
    static String publish(String name, String content) throws NoSuchAlgorithmException {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(content.getBytes());
        String hash = HexFormat.of().formatHex(digest, 0, 4);
        int dot = name.lastIndexOf('.');
        return name.substring(0, dot) + "." + hash + name.substring(dot);
    }

    public static void main(String[] args) throws NoSuchAlgorithmException {
        String monday = publish("app.js", "show('hello')");
        String tuesday = publish("app.js", "show('hello again')");
        String wednesday = publish("app.js", "show('hello again')");      // released again without a change

        String[][] days = {{"Monday", monday}, {"Tuesday", tuesday}, {"Wednesday", wednesday}};
        for (String[] day : days) {
            System.out.printf("%-10s index.html says <script src=\"/%s\">%n", day[0], day[1]);
        }
        System.out.println("Tuesday needs a new download: " + !tuesday.equals(monday));
        System.out.println("Wednesday needs a new download: " + !wednesday.equals(tuesday));
    }
}
