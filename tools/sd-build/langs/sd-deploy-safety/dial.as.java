//== starter
record Rule(int percent, List<String> always, List<String> never) {}

/** The number of a user from 0 to 99, ready for use. */
static int bucket(String flag, String user) {
    long rest = 0;
    for (int word : sha256(flag + ":" + user)) rest = ((rest << 32) + Integer.toUnsignedLong(word)) % 100;
    return (int) rest;
}

/** SHA-256 for texts of up to 55 letters. In a real program the class MessageDigest does this. */
static int[] sha256(String text) {
    int[] w = new int[64], k = new int[64], start = new int[8];
    int count = 0;
    for (int n = 2; count < 64; n++) {                       // the constants come from the first 64 primes
        boolean prime = true;
        for (int d = 2; d * d <= n; d++) if (n % d == 0) prime = false;
        if (!prime) continue;
        if (count < 8) start[count] = (int) (long) (Math.sqrt(n) % 1 * 4294967296.0);
        k[count++] = (int) (long) (Math.cbrt(n) % 1 * 4294967296.0);
    }
    for (int i = 0; i < text.length(); i++) w[i / 4] |= text.charAt(i) << (24 - i % 4 * 8);
    w[text.length() / 4] |= 0x80 << (24 - text.length() % 4 * 8);
    w[15] = text.length() * 8;
    for (int i = 16; i < 64; i++) {
        w[i] = w[i - 16] + w[i - 7] + (turn(w[i - 15], 7) ^ turn(w[i - 15], 18) ^ w[i - 15] >>> 3)
                + (turn(w[i - 2], 17) ^ turn(w[i - 2], 19) ^ w[i - 2] >>> 10);
    }
    int[] s = start.clone();
    for (int i = 0; i < 64; i++) {
        int one = s[7] + k[i] + w[i] + (turn(s[4], 6) ^ turn(s[4], 11) ^ turn(s[4], 25)) + (s[4] & s[5] ^ ~s[4] & s[6]);
        int two = (turn(s[0], 2) ^ turn(s[0], 13) ^ turn(s[0], 22)) + (s[0] & s[1] ^ s[0] & s[2] ^ s[1] & s[2]);
        for (int j = 7; j > 0; j--) s[j] = s[j - 1];
        s[4] += one;
        s[0] = one + two;
    }
    for (int i = 0; i < 8; i++) s[i] += start[i];
    return s;
}

static int turn(int word, int bits) {
    return word >>> bits | word << (32 - bits);
}

static Boolean isOn(String flag, String user, Map<String, Rule> settings) {
    // your code here. A rule without always and never has empty lists there
    return null;
}
//== solution
record Rule(int percent, List<String> always, List<String> never) {}

/** The number of a user from 0 to 99, ready for use. */
static int bucket(String flag, String user) {
    long rest = 0;
    for (int word : sha256(flag + ":" + user)) rest = ((rest << 32) + Integer.toUnsignedLong(word)) % 100;
    return (int) rest;
}

/** SHA-256 for texts of up to 55 letters. In a real program the class MessageDigest does this. */
static int[] sha256(String text) {
    int[] w = new int[64], k = new int[64], start = new int[8];
    int count = 0;
    for (int n = 2; count < 64; n++) {                       // the constants come from the first 64 primes
        boolean prime = true;
        for (int d = 2; d * d <= n; d++) if (n % d == 0) prime = false;
        if (!prime) continue;
        if (count < 8) start[count] = (int) (long) (Math.sqrt(n) % 1 * 4294967296.0);
        k[count++] = (int) (long) (Math.cbrt(n) % 1 * 4294967296.0);
    }
    for (int i = 0; i < text.length(); i++) w[i / 4] |= text.charAt(i) << (24 - i % 4 * 8);
    w[text.length() / 4] |= 0x80 << (24 - text.length() % 4 * 8);
    w[15] = text.length() * 8;
    for (int i = 16; i < 64; i++) {
        w[i] = w[i - 16] + w[i - 7] + (turn(w[i - 15], 7) ^ turn(w[i - 15], 18) ^ w[i - 15] >>> 3)
                + (turn(w[i - 2], 17) ^ turn(w[i - 2], 19) ^ w[i - 2] >>> 10);
    }
    int[] s = start.clone();
    for (int i = 0; i < 64; i++) {
        int one = s[7] + k[i] + w[i] + (turn(s[4], 6) ^ turn(s[4], 11) ^ turn(s[4], 25)) + (s[4] & s[5] ^ ~s[4] & s[6]);
        int two = (turn(s[0], 2) ^ turn(s[0], 13) ^ turn(s[0], 22)) + (s[0] & s[1] ^ s[0] & s[2] ^ s[1] & s[2]);
        for (int j = 7; j > 0; j--) s[j] = s[j - 1];
        s[4] += one;
        s[0] = one + two;
    }
    for (int i = 0; i < 8; i++) s[i] += start[i];
    return s;
}

static int turn(int word, int bits) {
    return word >>> bits | word << (32 - bits);
}

static Boolean isOn(String flag, String user, Map<String, Rule> settings) {
    Rule rule = settings.get(flag);
    if (rule == null || rule.never().contains(user)) return false;
    if (rule.always().contains(user)) return true;
    int percent = rule.percent();
    if (percent < 0 || percent > 100) percent = 0;
    return bucket(flag, user) < percent;
}
//== tests
isOn("new-checkout", "u1", Map.of("new-checkout", new Rule(8, List.of(), List.of())))
isOn("new-checkout", "u1", Map.of("new-checkout", new Rule(7, List.of(), List.of())))
isOn("other", "u1", Map.of("new-checkout", new Rule(100, List.of(), List.of())))
isOn("new-checkout", "u3", Map.of("new-checkout", new Rule(0, List.of("u3"), List.of())))
isOn("new-checkout", "u1", Map.of("new-checkout", new Rule(100, List.of("u1"), List.of("u1"))))
isOn("new-checkout", "u1", Map.of("new-checkout", new Rule(900, List.of(), List.of())))
