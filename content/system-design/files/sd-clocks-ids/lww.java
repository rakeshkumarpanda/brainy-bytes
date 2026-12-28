// 4.2 Time, order and unique ids
// Program "lww" in Java, from the Brainy Bytes System Design subject.
// Run it with java lww.java (Java 21 or newer).

// The later timestamp wins. Two servers, and the clock of the second one is a little behind.
import java.util.Random;

public class Main {
    static class Register {
        private long stamp = -1;
        private String value;

        boolean write(long stamp, String value) {
            if (stamp > this.stamp) {
                this.stamp = stamp;
                this.value = value;
                return true;
            }
            return false;                              // an older stamp: thrown away, and nobody is told
        }
    }

    public static void main(String[] args) {
        var one = new Register();
        System.out.println("true time 1000, server A stamps 1000: " + one.write(1000, "Main Street"));
        System.out.println("true time 1050, server B stamps  950: " + one.write(1050 - 100, "Station Road"));
        System.out.println("the register says: " + one.value);

        System.out.println();
        System.out.println("clock error   confirmed writes that vanished although they came later");
        for (int error : new int[] {0, 10, 50, 100, 500}) {
            var random = new Random(2);
            var r = new Register();
            int trueTime = 0, lost = 0;
            for (int n = 0; n < 10_000; n++) {
                trueTime += random.nextInt(1, 101);    // about 50 ms between two writes of the same key
                int behind = random.nextDouble() < 0.5 ? error : 0;
                if (!r.write(trueTime - behind, "" + n)) lost++;
            }
            System.out.printf("%8d ms   %5d of 10000%n", error, lost);
        }
    }
}
