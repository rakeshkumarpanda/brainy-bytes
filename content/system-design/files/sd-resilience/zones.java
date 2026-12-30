// 6.7 Resilience: when the neighbours are in trouble
// Program "zones" in Java, from the Brainy Bytes System Design subject.
// Run it with java zones.java (Java 21 or newer).

// How much must run so that one zone may fail and nobody has to react?
public class Main {
    public static void main(String[] args) {
        int needed = 60;                     // servers for the busiest hour
        System.out.println("zones   per zone   in all   extra   load on a normal busy day");
        for (int zones : new int[] {2, 3, 4, 6}) {
            int perZone = Math.ceilDiv(needed, zones - 1);
            int total = perZone * zones;
            System.out.printf("%5d %10d %8d %6.0f%% %11.0f%%%n", zones, perZone, total, 100.0 * total / needed - 100, 100.0 * needed / total);
        }
    }
}
