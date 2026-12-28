//== starter
// null means no limit, so the result is an Integer and not an int
static Integer keep(int status, String cacheControl) {
    // your code here
    return 0;
}
//== solution
// null means no limit, so the result is an Integer and not an int
static Integer keep(int status, String cacheControl) {
    List<String> parts = new ArrayList<>();
    for (String part : cacheControl.split(",")) parts.add(part.strip().toLowerCase());
    if (parts.contains("no-store") || parts.contains("no-cache")) return 0;
    for (String part : parts) {
        if (part.startsWith("max-age=")) return Integer.parseInt(part.substring("max-age=".length()));
    }
    if (status == 301 || status == 308) return null;
    return 0;
}
//== tests
keep(301, "")
keep(302, "")
keep(302, "private, max-age=90")
keep(301, "no-store")
keep(308, "max-age=0")
keep(301, "Public, Max-Age=60")
