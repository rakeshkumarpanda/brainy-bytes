//@note An int in Java has exactly 32 bits and drops what does not fit, so the sliding number needs no & as in Python. The operator >>> shifts without looking at the sign.
//@varies The random bytes of Java are others than those of Python, so the blocks by content are cut at other places. The blocks of equal size give the same numbers, and the conclusion is the same.
// Cut a file into blocks in two ways, put one byte in at the front, and see how much must be sent again.
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.List;
import java.util.Random;
import java.util.Set;
import java.util.function.Function;

public class Main {
    static final byte[] FILE = new byte[60_000];
    static final int[] GEAR = new int[256];                    // one random number for each possible byte

    static List<byte[]> fixed(byte[] data) {
        int size = 2048;
        List<byte[]> parts = new ArrayList<>();
        //@ The usual way: a cut after every 2,048 bytes.
        for (int i = 0; i < data.length; i += size) parts.add(Arrays.copyOfRange(data, i, Math.min(i + size, data.length)));
        return parts;
    }

    static List<byte[]> byContent(byte[] data) {
        int low = 512, high = 8192;
        List<byte[]> parts = new ArrayList<>();
        int start = 0, h = 0;
        for (int i = 0; i < data.length; i++) {
            //@ The sliding number. Old bytes are pushed out on the left, so only the last 32 count.
            h = (h << 1) + GEAR[data[i] & 0xFF];               // only the last 32 bytes have a say
            int length = i + 1 - start;
            //@ Cut where the first eleven bits are zero, but not too early and not too late.
            if (length >= low && h >>> 21 == 0 || length == high) {       // true for about 1 of 2,048 places
                parts.add(Arrays.copyOfRange(data, start, i + 1));
                start = i + 1;
            }
        }
        if (start < data.length) parts.add(Arrays.copyOfRange(data, start, data.length));
        return parts;
    }

    static String sha256(byte[] part) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(part));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                // every Java has SHA-256
        }
    }

    static String again(Function<byte[], List<byte[]>> cut, byte[] old, byte[] now) {
        Set<String> known = new HashSet<>();
        for (byte[] part : cut.apply(old)) known.add(sha256(part));
        List<byte[]> parts = cut.apply(now);
        List<byte[]> fresh = parts.stream().filter(part -> !known.contains(sha256(part))).toList();
        int bytes = fresh.stream().mapToInt(part -> part.length).sum();
        return parts.size() + " blocks, " + fresh.size() + " to send, " + bytes + " bytes";
    }

    /** The file with some new bytes at one place, where they replace the given number of old ones. */
    static byte[] change(int place, String bytes, int replaced) {
        byte[] now = Arrays.copyOf(FILE, FILE.length + bytes.length() - replaced);
        System.arraycopy(bytes.getBytes(), 0, now, place, bytes.length());
        System.arraycopy(FILE, place + replaced, now, place + bytes.length(), FILE.length - place - replaced);
        return now;
    }

    static void show(String name, byte[] now) {
        System.out.println(name);
        System.out.println("   equal size: " + again(Main::fixed, FILE, now));
        System.out.println("   by content: " + again(Main::byContent, FILE, now));
    }

    public static void main(String[] args) {
        var dice = new Random(1);
        dice.nextBytes(FILE);
        Arrays.setAll(GEAR, i -> dice.nextInt());
        show("one byte at the front", change(0, "X", 0));
        show("ten bytes in the middle", change(30_000, "0123456789", 0));
        show("one byte replaced", change(30_000, "X", 1));
    }
}
