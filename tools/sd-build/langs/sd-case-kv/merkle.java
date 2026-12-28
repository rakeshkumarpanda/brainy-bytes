//@note A TreeMap gives the keys in order, which both copies need, because the hash of a box depends on the order of its lines. The hash has 64 bits, and Long.remainderUnsigned divides it without a sign.
// Two copies of 4,096 keys. Three keys differ. How much must be sent to find them?
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;

public class Main {
    static final int LEAVES = 256;

    static String h(String text) {
        try {
            byte[] hash = MessageDigest.getInstance("SHA-256").digest(text.getBytes());
            return HexFormat.of().formatHex(hash, 0, 8);
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                    // every Java has SHA-256
        }
    }

    record Tree(List<List<String>> levels, List<List<String>> boxes) {}

    static Tree tree(Map<String, String> data) {                   // level 0 is the top, the last level has 256 boxes
        List<List<String>> boxes = new ArrayList<>();
        for (int i = 0; i < LEAVES; i++) boxes.add(new ArrayList<>());
        data.forEach((key, value) -> {
            int box = (int) Long.remainderUnsigned(Long.parseUnsignedLong(h(key), 16), LEAVES);
            boxes.get(box).add(key + "=" + value);
        });
        List<String> level = boxes.stream().map(box -> h(String.join("|", box))).toList();
        List<List<String>> levels = new ArrayList<>(List.of(level));
        while (level.size() > 1) {
            List<String> above = new ArrayList<>();
            for (int i = 0; i < level.size(); i += 2) above.add(h(level.get(i) + level.get(i + 1)));
            level = above;
            levels.addFirst(level);
        }
        return new Tree(levels, boxes);
    }

    public static void main(String[] args) {
        Map<String, String> one = new TreeMap<>();
        for (int n = 0; n < 4096; n++) one.put("cart:" + n, "value " + n);
        Map<String, String> two = new TreeMap<>(one);
        two.put("cart:77", "old value");
        two.put("cart:3001", "old value");
        two.remove("cart:1500");

        Tree a = tree(one), b = tree(two);
        List<Integer> look = List.of(0), bad = List.of();          // begin with the single number at the top
        int asked = 0;
        for (int depth = 0; depth < a.levels().size(); depth++) {
            List<String> left = a.levels().get(depth), right = b.levels().get(depth);
            asked += look.size();
            bad = look.stream().filter(i -> !left.get(i).equals(right.get(i))).toList();
            System.out.printf("level %d: %d numbers compared, %d differ%n", depth, look.size(), bad.size());
            look = new ArrayList<>();
            for (int i : bad) look.addAll(List.of(2 * i, 2 * i + 1));
        }
        int sent = 0;
        Set<String> found = new TreeSet<>();
        for (int i : bad) {
            List<String> left = a.boxes().get(i), right = b.boxes().get(i);
            sent += left.size();
            for (String line : left) if (!right.contains(line)) found.add(line.split("=")[0]);
            for (String line : right) if (!left.contains(line)) found.add(line.split("=")[0]);
        }
        System.out.println("numbers compared in all: " + asked + "  keys sent: " + sent + " of " + one.size());
        System.out.println("the difference: " + found);
    }
}
