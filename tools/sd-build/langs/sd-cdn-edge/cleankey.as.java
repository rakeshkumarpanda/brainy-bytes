//== starter
record Param(String name, String value) {}

static String cacheKey(String path, List<Param> params, String language, List<String> allowed) {
    // your code here
    return "";
}
//== solution
record Param(String name, String value) {}

static String cacheKey(String path, List<Param> params, String language, List<String> allowed) {
    List<String> kept = new ArrayList<>();
    for (Param p : params) {
        if (allowed.contains(p.name())) kept.add(p.name() + "=" + p.value());
    }
    Collections.sort(kept);
    String query = kept.isEmpty() ? "" : "?" + String.join("&", kept);
    String lang = language.substring(0, 2).toLowerCase();
    if (!List.of("de", "fr", "en").contains(lang)) lang = "en";
    return path + query + "|" + lang;
}
//== tests
cacheKey("/shoes", List.of(new Param("size", "42"), new Param("utm", "mail"), new Param("color", "red")), "de-AT,de", List.of("size", "color"))
cacheKey("/shoes", List.of(new Param("utm", "x")), "EN-us", List.of("size"))
cacheKey("/", List.of(), "ja", List.of())
