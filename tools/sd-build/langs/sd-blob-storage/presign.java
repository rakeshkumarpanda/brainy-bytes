//@note The class Mac makes the HMAC, and MessageDigest.isEqual compares it without telling by its speed how many letters were right. A record cannot be changed, so the forged addresses at the end are new records with one other value.
// A signed address: the app writes a permission into the URL, and the store checks it without asking the app.
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.HexFormat;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class Main {
    static final byte[] SECRET = "known to the app and the store only".getBytes();

    record SignedUrl(String method, String key, int max, int expires, String sig) {}

    static String sign(String method, String key, int maxBytes, int expires) throws GeneralSecurityException {
        String text = method + " " + key + " " + maxBytes + " " + expires;
        Mac hmac = Mac.getInstance("HmacSHA256");
        hmac.init(new SecretKeySpec(SECRET, "HmacSHA256"));
        return HexFormat.of().formatHex(hmac.doFinal(text.getBytes())).substring(0, 16);
    }

    static SignedUrl makeUrl(String method, String key, int maxBytes, int now, int seconds) throws GeneralSecurityException {
        int expires = now + seconds;
        return new SignedUrl(method, key, maxBytes, expires, sign(method, key, maxBytes, expires));
    }

    static String storeCheck(SignedUrl url, String method, int size, int now) throws GeneralSecurityException {
        String good = sign(method, url.key(), url.max(), url.expires());
        if (!MessageDigest.isEqual(good.getBytes(), url.sig().getBytes())) return "403 wrong signature";
        if (now > url.expires()) return "403 too late";
        if (size > url.max()) return "413 too large";
        return "200 stored";
    }

    public static void main(String[] args) throws GeneralSecurityException {
        SignedUrl url = makeUrl("PUT", "users/17/cat.jpg", 5_000_000, 1000, 300);
        System.out.println("signature " + url.sig());
        System.out.println("as agreed         " + storeCheck(url, "PUT", 2_000_000, 1100));
        System.out.println("ten minutes later " + storeCheck(url, "PUT", 2_000_000, 1600));
        System.out.println("a huge file       " + storeCheck(url, "PUT", 9_000_000, 1100));
        System.out.println("DELETE instead    " + storeCheck(url, "DELETE", 0, 1100));
        SignedUrl otherFile = new SignedUrl(url.method(), "users/18/cat.jpg", url.max(), url.expires(), url.sig());
        System.out.println("other user's file " + storeCheck(otherFile, "PUT", 2_000_000, 1100));
        SignedUrl longer = new SignedUrl(url.method(), url.key(), url.max(), 9999, url.sig());
        System.out.println("longer time       " + storeCheck(longer, "PUT", 2_000_000, 1600));
    }
}
