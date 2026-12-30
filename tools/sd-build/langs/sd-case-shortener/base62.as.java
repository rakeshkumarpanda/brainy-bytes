//== starter
static final String LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

static String encode(long n) {
    // your code here
    return "";
}

// A Long may be null, a long may not. Return null where the task says None
static Long decode(String code) {
    // your code here
    return null;
}
//== solution
static final String LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

static String encode(long n) {
    StringBuilder out = new StringBuilder();
    do {
        out.append(LETTERS.charAt((int) (n % 62)));
        n /= 62;
    } while (n > 0);
    return out.reverse().toString();
}

static Long decode(String code) {
    if (code.isEmpty()) return null;
    long n = 0;
    for (char c : code.toCharArray()) {
        int value = LETTERS.indexOf(c);
        if (value < 0) return null;
        n = n * 62 + value;
    }
    return n;
}
//== tests
encode(125)
encode(0)
decode("21")
decode(encode(6000000000L)) == 6000000000L
decode("a-b")
decode("")
