// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Assignment: Ask the questions in the right order. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-claims.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// aud is a String or a List<String>. A claim that is missing is null.
record Token(String alg, Boolean sealOk, String iss, Object aud, Integer exp, String sub) {}

static String decide(Token token, Map<String, String> rules, int now) {
    // your code here
    return "";
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("decide(new Token(\"RS256\", true, \"L\", \"orders\", 100, \"asha\"), Map.of(\"L\", \"RS256\", \"me\", \"orders\"), 50)", "ok asha", () -> decide(new Token("RS256", true, "L", "orders", 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50));
        check("decide(new Token(\"none\", false, \"L\", \"orders\", 100, \"asha\"), Map.of(\"L\", \"RS256\", \"me\", \"orders\"), 50)", "method", () -> decide(new Token("none", false, "L", "orders", 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50));
        check("decide(new Token(\"RS256\", true, \"L\", List.of(\"photos\", \"mail\"), 100, \"asha\"), Map.of(\"L\", \"RS256\", \"me\", \"orders\"), 50)", "audience", () -> decide(new Token("RS256", true, "L", List.of("photos", "mail"), 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50));
        check("decide(new Token(\"RS256\", true, \"L\", \"my-orders\", 100, \"asha\"), Map.of(\"L\", \"RS256\", \"me\", \"orders\"), 50)", "audience", () -> decide(new Token("RS256", true, "L", "my-orders", 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50));
        check("decide(new Token(\"RS256\", true, \"L\", List.of(\"orders\"), 100, \"asha\"), Map.of(\"L\", \"RS256\", \"me\", \"orders\"), 129)", "ok asha", () -> decide(new Token("RS256", true, "L", List.of("orders"), 100, "asha"), Map.of("L", "RS256", "me", "orders"), 129));
        check("decide(new Token(\"RS256\", true, \"L\", List.of(\"orders\"), null, \"asha\"), Map.of(\"L\", \"RS256\", \"me\", \"orders\"), 5)", "expired", () -> decide(new Token("RS256", true, "L", List.of("orders"), null, "asha"), Map.of("L", "RS256", "me", "orders"), 5));
        check("decide(new Token(\"orders\", true, \"me\", \"orders\", 100, \"asha\"), Map.of(\"L\", \"RS256\", \"me\", \"orders\"), 50)", "issuer", () -> decide(new Token("orders", true, "me", "orders", 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50));
    }
}
