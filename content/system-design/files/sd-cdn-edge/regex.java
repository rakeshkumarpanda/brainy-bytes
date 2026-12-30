// 2.3 CDNs and the edge
// Program "regex" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java regex.java (Java 21 or newer).

// How much work a pattern with several stars can cause. We count the steps of a simple backtracking matcher.
public class Main {
    static class Matcher {
        final String pattern, text;
        int count = 0;

        Matcher(String pattern, String text) {
            this.pattern = pattern;
            this.text = text;
        }

        boolean match(int p, int t) {                    // does the pattern from p on fit the text from t on
            count++;
            if (p == pattern.length()) return true;
            if (pattern.charAt(p) == '*') {              // a star takes as much as it can, then gives back
                for (int end = text.length(); end >= t; end--) {
                    if (match(p + 1, end)) return true;
                }
                return false;
            }
            return t < text.length() && text.charAt(t) == pattern.charAt(p) && match(p + 1, t + 1);
        }
    }

    static int steps(String pattern, String text) {
        var matcher = new Matcher(pattern, text);
        for (int start = 0; start <= text.length(); start++) {      // try every place in the text
            if (matcher.match(0, start)) break;
        }
        return matcher.count;
    }

    public static void main(String[] args) {
        System.out.println("length   steps when = is there   steps when it is missing");
        for (int n : new int[] {10, 20, 40, 80}) {
            System.out.printf("%6d   %,21d   %,24d%n", n, steps("**=*", "x=" + "x".repeat(n - 2)), steps("**=*", "x".repeat(n)));
        }
        System.out.printf("one star, 80 letters, no = in the text: %,d steps%n", steps("*=*", "x".repeat(80)));
        System.out.println("'=' in text, 80 letters: " + "x".repeat(80).contains("=") + " after at most 80 looks");
    }
}
