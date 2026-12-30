// 2.4 Object and blob storage
// Program "scrub" in Java, from the Brainy Bytes System Design subject.
// Run it with java scrub.java (Java 21 or newer).

// Silent damage: a bit flips on a disk, nobody notices, and a patrol finds and repairs it.
import java.util.zip.CRC32;

public class Main {
    static class Copy {
        byte[] data;
        final long sum;

        Copy(String text) {
            data = text.getBytes();
            sum = checksum(data);
        }

        boolean healthy() {
            return checksum(data) == sum;
        }
    }

    static long checksum(byte[] data) {
        CRC32 crc = new CRC32();
        crc.update(data);
        return crc.getValue();
    }

    static final Copy[] disks = {new Copy("salary 5000"), new Copy("salary 5000"), new Copy("salary 5000")};

    static String carelessRead() {
        return new String(disks[0].data);
    }

    static String carefulRead() {
        for (int number = 0; number < disks.length; number++) {
            if (disks[number].healthy()) return new String(disks[number].data) + " (from disk " + number + ")";
        }
        return null;
    }

    static int patrol() {
        Copy good = null;
        for (Copy copy : disks) {
            if (good == null && copy.healthy()) good = copy;
        }
        if (good == null) throw new IllegalStateException("no healthy copy is left");
        int repaired = 0;
        for (Copy copy : disks) {
            if (!copy.healthy()) {
                copy.data = good.data.clone();
                repaired++;
            }
        }
        return repaired;
    }

    public static void main(String[] args) {
        disks[0].data[7] ^= 0b0000100;                          // one single bit on disk 0 changes
        System.out.println("disk 0 now says: " + new String(disks[0].data));
        System.out.println("no check:        " + carelessRead());
        System.out.println("with a checksum: " + carefulRead());
        System.out.println("patrol repaired: " + patrol());
        System.out.println("after the patrol: " + carefulRead());
    }
}
