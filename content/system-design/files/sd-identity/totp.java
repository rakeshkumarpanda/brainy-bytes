// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "totp" in Java, from the Brainy Bytes System Design subject.
// Run it with java totp.java (Java 21 or newer).

// The six digits in an authenticator app: a shared secret, the clock and one HMAC (RFC 6238).
import java.nio.ByteBuffer;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class Main {
    static final byte[] SECRET = "12345678901234567890".getBytes();         // the test secret of the RFC, never use it
    static long used = -1;

    static String code(byte[] secret, long step, int digits) throws GeneralSecurityException {
        Mac mac = Mac.getInstance("HmacSHA1");
        mac.init(new SecretKeySpec(secret, "HmacSHA1"));
        byte[] h = mac.doFinal(ByteBuffer.allocate(8).putLong(step).array());
        int start = h[h.length - 1] & 15;                                   // the last half byte says where to look
        int number = ByteBuffer.wrap(h).getInt(start) & 0x7FFFFFFF;
        return ("%0" + digits + "d").formatted(number % (int) Math.pow(10, digits));
    }

    static String code(long step) throws GeneralSecurityException {
        return code(SECRET, step, 6);
    }

    static boolean check(String typed, long now) throws GeneralSecurityException {
        for (long step : new long[] {now / 30, now / 30 - 1}) {             // now, or one step late
            if (step > used && MessageDigest.isEqual(typed.getBytes(), code(step).getBytes())) {
                used = step;                                                // each code opens the door once
                return true;
            }
        }
        return false;
    }

    public static void main(String[] args) throws GeneralSecurityException {
        System.out.println("test vector of the RFC at 59 s: " + code(SECRET, 59 / 30, 8));
        String phone = code(1000 / 30);
        System.out.println("the app shows " + phone + " at second 1000");
        System.out.println("typed at 1010: " + check(phone, 1010));
        System.out.println("the same code again at 1012: " + check(phone, 1012));
        String late = code(1030 / 30);
        System.out.println("a code from 1030, typed at 1055: " + check(late, 1055));
        System.out.println("a code from 1000, typed at 1100: " + check(phone, 1100));
    }
}
