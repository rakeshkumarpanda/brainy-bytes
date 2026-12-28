//@note Mac makes the seal. MessageDigest.isEqual does the work of compare_digest: it takes equally long wherever the first difference is. The body stays an array of bytes, because the seal is made from bytes.
// How a receiver checks that a webhook is real, whole and fresh. The sender and the receiver share a secret.
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.HashMap;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.Map;
import java.util.Set;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class Main {
    static final byte[] SECRET = "whsec_demo_only".getBytes();
    static final Set<String> handled = new HashSet<>();

    static String seal(String time, byte[] body) throws GeneralSecurityException {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(SECRET, "HmacSHA256"));
        mac.update((time + ".").getBytes());                        // the time is a part of what is signed
        return HexFormat.of().formatHex(mac.doFinal(body));
    }

    static String sign(byte[] body, long now) throws GeneralSecurityException {
        return "t=" + now + ",v1=" + seal(String.valueOf(now), body);
    }

    static String receive(String header, byte[] body, String eventId, long now) throws GeneralSecurityException {
        Map<String, String> parts = new HashMap<>();
        for (String part : header.split(",")) {
            String[] pair = part.split("=", 2);
            parts.put(pair[0], pair[1]);
        }
        String right = seal(parts.get("t"), body);
        if (!MessageDigest.isEqual(right.getBytes(), parts.get("v1").getBytes())) {   // takes equally long wherever the first difference is
            return "400 wrong signature";
        }
        if (Math.abs(now - Long.parseLong(parts.get("t"))) > 300) return "400 too old";
        if (!handled.add(eventId)) return "200 already handled";
        return "200 put into the queue";
    }

    public static void main(String[] args) throws GeneralSecurityException {
        String text = "{\"id\":\"evt_1\",\"type\":\"order.paid\",\"amount\":500}";
        byte[] body = text.getBytes();
        String header = sign(body, 1000);
        System.out.println(header.substring(0, 30) + "...");
        System.out.println("the real one        : " + receive(header, body, "evt_1", 1002));
        System.out.println("sent again          : " + receive(sign(body, 1060), body, "evt_1", 1061));
        System.out.println("amount changed      : " + receive(header, text.replace("500", "900").getBytes(), "evt_1", 1002));
        System.out.println("one space added     : " + receive(header, text.replace(":", ": ").getBytes(), "evt_1", 1002));
        System.out.println("replayed an hour on : " + receive(header, body, "evt_1", 4600));
        System.out.println("new time, old seal  : " + receive(header.replace("t=1000", "t=4600"), body, "evt_1", 4600));
    }
}
