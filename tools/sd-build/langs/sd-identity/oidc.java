//@note The keys and the class Signature come with Java, so only the JSON needs a package. The function check throws a Refused with the reason, and enter turns it into text. In a project take Spring Security or the package nimbus-jose-jwt.
// OpenID Connect: the login server signs an ID token, and the shop checks every part of it before it believes a word.
import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.security.GeneralSecurityException;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.PublicKey;
import java.security.SecureRandom;
import java.security.Signature;
import java.util.Base64;
import java.util.HashMap;
import java.util.Map;
import java.util.function.Consumer;
import java.util.stream.Collectors;

public class Main {
    static final String ISSUER = "https://login.example", CLIENT = "tea-shop";
    static final long NOW = 1_000_000;
    static final Gson JSON = new Gson();

    static String b64(byte[] data) { return Base64.getUrlEncoder().withoutPadding().encodeToString(data); }

    static JsonObject read(String part) { return JSON.fromJson(new String(Base64.getUrlDecoder().decode(part)), JsonObject.class); }

    static class LoginServer {
        private final Map<String, KeyPair> keys = new HashMap<>();
        private String current;

        LoginServer() throws GeneralSecurityException { rotate("2026-11"); }

        void rotate(String kid) throws GeneralSecurityException {
            var generator = KeyPairGenerator.getInstance("RSA");
            generator.initialize(2048);
            keys.put(kid, generator.generateKeyPair());
            current = kid;
        }

        //@ Public keys at a public address. In real life this is a JSON document.
        Map<String, PublicKey> jwks() {                         // a public address, everybody may read it
            return keys.entrySet().stream().collect(Collectors.toMap(Map.Entry::getKey, entry -> entry.getValue().getPublic()));
        }

        String idToken(String nonce, Consumer<JsonObject> changes) throws GeneralSecurityException {
            JsonObject claims = new JsonObject();
            claims.addProperty("iss", ISSUER);
            claims.addProperty("aud", CLIENT);
            claims.addProperty("sub", "u-81723");
            claims.addProperty("email", "asha@mail.example");
            claims.addProperty("email_verified", true);
            claims.addProperty("iat", NOW);
            claims.addProperty("exp", NOW + 300);
            claims.addProperty("nonce", nonce);
            changes.accept(claims);
            String head = JSON.toJson(Map.of("alg", "RS256", "kid", current));
            String body = b64(head.getBytes()) + "." + b64(claims.toString().getBytes());
            Signature signer = Signature.getInstance("SHA256withRSA");
            signer.initSign(keys.get(current).getPrivate());
            signer.update(body.getBytes());
            return body + "." + b64(signer.sign());
        }
    }

    static class Refused extends Exception {
        Refused(String reason) { super(reason); }
    }

    static class Shop {
        record Person(String issuer, String subject) {}

        private final LoginServer login;
        private final Map<Person, Integer> accounts = new HashMap<>();
        private Map<String, PublicKey> known = Map.of();
        int fetched = 0;

        Shop(LoginServer login) { this.login = login; }

        PublicKey key(String kid) {
            //@ This is how a change of keys arrives at the shop without anybody typing anything.
            if (!known.containsKey(kid)) {                      // an unknown key: look once at the address of the issuer
                known = login.jwks();
                fetched++;
            }
            return known.get(kid);
        }

        JsonObject check(String token, String nonce) throws Refused, GeneralSecurityException {
            String[] parts = token.split("\\.");
            JsonObject head = read(parts[0]), payload = read(parts[1]);
            PublicKey key = key(head.get("kid").getAsString());
            if (!head.get("alg").getAsString().equals("RS256") || key == null) throw new Refused("method or key");
            Signature checker = Signature.getInstance("SHA256withRSA");
            checker.initVerify(key);
            checker.update((parts[0] + "." + parts[1]).getBytes());
            if (!checker.verify(Base64.getUrlDecoder().decode(parts[2]))) throw new Refused("signature");
            if (!payload.get("iss").getAsString().equals(ISSUER)) throw new Refused("issuer");
            //@ The question that access tokens could not answer.
            if (!payload.get("aud").getAsString().equals(CLIENT)) throw new Refused("made for " + payload.get("aud").getAsString());
            if (NOW >= payload.get("exp").getAsLong()) throw new Refused("too old");
            //@ The token must belong to the journey that this browser has begun.
            if (!payload.get("nonce").getAsString().equals(nonce)) throw new Refused("belongs to another login");
            return payload;
        }

        String enter(String token, String nonce) throws GeneralSecurityException {
            try {
                JsonObject payload = check(token, nonce);
                //@ The one key that stays the same.
                Person who = new Person(payload.get("iss").getAsString(), payload.get("sub").getAsString());      // this pair is the person, not the mail address
                boolean fresh = !accounts.containsKey(who);
                if (fresh) accounts.put(who, accounts.size() + 1);
                return "account " + accounts.get(who) + (fresh ? " (new)" : "");
            } catch (Refused reason) {
                return "refused: " + reason.getMessage();
            }
        }
    }

    public static void main(String[] args) throws GeneralSecurityException {
        var login = new LoginServer();
        var shop = new Shop(login);
        byte[] random = new byte[16];
        new SecureRandom().nextBytes(random);
        String n = b64(random);
        Consumer<JsonObject> nothing = claims -> {};
        System.out.println("first visit:            " + shop.enter(login.idToken(n, nothing), n));
        System.out.println("new mail address:       " + shop.enter(login.idToken(n, c -> c.addProperty("email", "asha.new@mail.example")), n));
        System.out.println("same mail, other person: " + shop.enter(login.idToken(n, c -> c.addProperty("sub", "u-99001")), n));
        System.out.println("made for another shop:  " + shop.enter(login.idToken(n, c -> c.addProperty("aud", "photo-app")), n));
        System.out.println("another login attempt:  " + shop.enter(login.idToken("somebody-elses", nothing), n));
        System.out.println("yesterday:              " + shop.enter(login.idToken(n, c -> c.addProperty("exp", NOW - 86400)), n));
        login.rotate("2026-12");
        System.out.println("after a key change:     " + shop.enter(login.idToken(n, nothing), n) + " | keys fetched " + shop.fetched + " times");
        var fake = new LoginServer();
        System.out.println("signed by somebody else: " + shop.enter(fake.idToken(n, nothing), n));
    }
}
