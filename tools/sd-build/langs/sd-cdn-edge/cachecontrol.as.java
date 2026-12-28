//== starter
static int edgeTtl(String header) {
    // your code here
    return -1;
}
//== solution
static int edgeTtl(String header) {
    Map<String, String> words = new HashMap<>();
    for (String part : header.toLowerCase().split(",")) {
        String[] pair = part.trim().split("=");
        words.put(pair[0], pair.length > 1 ? pair[1] : "");
    }
    for (String word : List.of("private", "no-store", "no-cache")) {
        if (words.containsKey(word)) return 0;
    }
    for (String name : List.of("s-maxage", "max-age")) {
        if (words.containsKey(name)) return Integer.parseInt(words.get(name));
    }
    return 0;
}
//== tests
edgeTtl("public, max-age=10, s-maxage=60")
edgeTtl("Max-Age=300")
edgeTtl("private, max-age=600")
edgeTtl("max-age=60, no-cache")
edgeTtl("")
