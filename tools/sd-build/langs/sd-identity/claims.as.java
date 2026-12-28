//== starter
// aud is a String or a List<String>. A claim that is missing is null.
record Token(String alg, Boolean sealOk, String iss, Object aud, Integer exp, String sub) {}

static String decide(Token token, Map<String, String> rules, int now) {
    // your code here
    return "";
}
//== solution
// aud is a String or a List<String>. A claim that is missing is null.
record Token(String alg, Boolean sealOk, String iss, Object aud, Integer exp, String sub) {}

static String decide(Token token, Map<String, String> rules, int now) {
    String issuer = token.iss();
    if (issuer == null || issuer.equals("me") || !rules.containsKey(issuer)) return "issuer";
    if (!rules.get(issuer).equals(token.alg())) return "method";
    if (token.sealOk() == null || !token.sealOk()) return "seal";
    List<?> audience = token.aud() instanceof List<?> many ? many : Arrays.asList(token.aud());      // one text becomes a list
    if (!audience.contains(rules.get("me"))) return "audience";
    if (token.exp() == null || now >= token.exp() + 30) return "expired";
    return "ok " + token.sub();
}
//== tests
decide(new Token("RS256", true, "L", "orders", 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50)
decide(new Token("none", false, "L", "orders", 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50)
decide(new Token("RS256", true, "L", List.of("photos", "mail"), 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50)
decide(new Token("RS256", true, "L", "my-orders", 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50)
decide(new Token("RS256", true, "L", List.of("orders"), 100, "asha"), Map.of("L", "RS256", "me", "orders"), 129)
decide(new Token("RS256", true, "L", List.of("orders"), null, "asha"), Map.of("L", "RS256", "me", "orders"), 5)
decide(new Token("orders", true, "me", "orders", 100, "asha"), Map.of("L", "RS256", "me", "orders"), 50)
