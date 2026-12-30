// 8.5 Design nearby search and ride hailing
// Program "geohash" in Java, from the Brainy Bytes System Design subject.
// Run it with java geohash.java (Java 21 or newer).

// From two numbers to one short word: the geohash of a place, and the edge where the trick fails.
public class Main {
    static final String LETTERS = "0123456789bcdefghjkmnpqrstuvwxyz";       // 32 letters, so each one stands for 5 bits

    /** Writes a number in binary, with zeros in front. */
    static String binary(int n, int digits) {
        String text = Integer.toBinaryString(n);
        return "0".repeat(digits - text.length()) + text;
    }

    static String geohash(double lat, double lon, int length) {
        int bits = length * 5 / 2;                                          // half of the bits for each direction
        int x = (int) ((lon + 180) / 360 * (1 << bits));                    // which column of the world, counted from the west
        int y = (int) ((lat + 90) / 180 * (1 << bits));                     // which row, counted from the south
        String columns = binary(x, bits), rows = binary(y, bits);
        StringBuilder mixed = new StringBuilder(), out = new StringBuilder();
        for (int i = 0; i < bits; i++) mixed.append(columns.charAt(i)).append(rows.charAt(i));
        for (int i = 0; i < mixed.length(); i += 5) {
            out.append(LETTERS.charAt(Integer.parseInt(mixed.substring(i, i + 5), 2)));
        }
        return out.toString();
    }

    static void show(String name, double lat, double lon) {
        System.out.printf("%-22s %s%n", name, geohash(lat, lon, 6));
    }

    public static void main(String[] args) {
        show("cafe", 12.9712, 77.6050);
        show("bank, 60 m away", 12.9716, 77.6054);
        show("park, 3 km away", 12.9760, 77.5790);
        show("Mysuru, 130 km away", 12.2958, 76.6394);

        System.out.println("two doors of one shop " + geohash(12.9712, 77.60741, 6) + " " + geohash(12.9712, 77.60743, 6));
    }
}
