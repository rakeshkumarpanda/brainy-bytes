// 6.9 Testing distributed systems
// Program "flaky" in Java, from the Brainy Bytes System Design subject.
// Run it with java flaky.java (Java 21 or newer).

// Tests that fail now and then without a reason. How often is the whole run red although the code is right?
public class Main {
    /** flaky: chance that a healthy test fails once. tries: a test may be repeated. */
    static double red(int tests, double flaky, int tries) {
        return 1 - Math.pow(1 - Math.pow(flaky, tries), tests);
    }

    public static void main(String[] args) {
        System.out.println("tests    0.15% flaky   1% flaky   1% with a second try");
        for (int tests : new int[] {10, 100, 1000, 10_000}) {
            System.out.printf("%,6d %11.1f%% %9.1f%% %11.1f%%%n",
                tests, 100 * red(tests, 0.0015, 1), 100 * red(tests, 0.01, 1), 100 * red(tests, 0.01, 2));
        }
    }
}
