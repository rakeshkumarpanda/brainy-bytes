// 4.2 Time, order and unique ids
// Program "hlc" in Java, from the Brainy Bytes System Design subject.
// Run it with java hlc.java (Java 21 or newer).

// A hybrid clock: as close to the wall clock as possible, and never out of order.
import java.util.List;

public class Main {
    // A stamp. Compare first l and then c.
    record Stamp(int l, int c) implements Comparable<Stamp> {
        public int compareTo(Stamp other) {
            return l != other.l ? Integer.compare(l, other.l) : Integer.compare(c, other.c);
        }

        public String toString() {
            return "(" + l + ", " + c + ")";
        }
    }

    static class Hybrid {
        private final int error;
        private int l = 0, c = 0;

        Hybrid(int error) {
            this.error = error;
        }

        // A local event, or a message leaves.
        Stamp now(int trueTime) {
            int wall = trueTime + error;
            if (wall > l) {
                l = wall;
                c = 0;
            } else {
                c++;
            }
            return new Stamp(l, c);
        }

        // A message with a stamp comes in.
        Stamp receive(int trueTime, Stamp message) {
            int wall = trueTime + error;
            int largest = Math.max(wall, Math.max(l, message.l()));
            if (largest == l && largest == message.l()) c = Math.max(c, message.c()) + 1;
            else if (largest == l) c++;
            else if (largest == message.l()) c = message.c() + 1;
            else c = 0;
            l = largest;
            return new Stamp(l, c);
        }
    }

    static <T extends Comparable<T>> boolean ordered(List<T> values) {
        for (int i = 1; i < values.size(); i++) {
            if (values.get(i - 1).compareTo(values.get(i)) >= 0) return false;
        }
        return true;
    }

    public static void main(String[] args) {
        Hybrid a = new Hybrid(0), b = new Hybrid(-100);    // the clock of B is 100 ms behind
        Stamp s1 = a.now(1000);
        System.out.println("true 1000  A writes            wall " + 1000 + "  stamp " + s1);
        Stamp s2 = b.receive(1020, s1);
        System.out.println("true 1020  B hears of it       wall " + (1020 - 100) + "   stamp " + s2);
        Stamp s3 = b.now(1050);
        System.out.println("true 1050  B writes            wall " + (1050 - 100) + "   stamp " + s3);
        Stamp s4 = b.now(1130);
        System.out.println("true 1130  B writes again      wall " + (1130 - 100) + "  stamp " + s4);
        System.out.println("in the right order: " + ordered(List.of(s1, s2, s3, s4)) + " | by the wall clocks it would be: " + ordered(List.of(1000, 920, 950, 1030)));
    }
}
