// 8.14 The low level design round
// Program "invariant" in Java, from the Brainy Bytes System Design subject.
// Run it with java invariant.java (Java 21 or newer).

// Random cars come and go. After every step we check the rule that must always be true.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;

public class Main {
    static class Lot {
        final Set<String> all;
        final List<String> free;
        final Map<String, String> used = new HashMap<>();

        Lot(List<String> names) {
            all = new HashSet<>(names);
            free = new ArrayList<>(names);
        }

        boolean enter(String plate) {
            if (used.containsKey(plate) || free.isEmpty()) return false;
            used.put(plate, free.removeLast());
            return true;
        }

        boolean leave(String plate) {
            if (!used.containsKey(plate)) return false;
            free.add(used.remove(plate));
            return true;
        }
    }

    static class ForgetfulLot extends Lot {                   // one check is missing
        ForgetfulLot(List<String> names) { super(names); }

        @Override
        boolean enter(String plate) {
            if (free.isEmpty()) return false;
            used.put(plate, free.removeLast());
            return true;
        }
    }

    static String broken(Lot lot) {                           // null means that all is well
        List<String> places = new ArrayList<>(lot.free);
        places.addAll(lot.used.values());
        Set<String> different = new HashSet<>(places);
        if (places.size() != different.size()) return "a spot is there twice";
        if (!different.equals(lot.all)) return "a spot is lost";
        return null;
    }

    static String firstFault(Lot lot, long seed, int steps) {
        var dice = new Random(seed);
        for (int n = 1; n <= steps; n++) {
            boolean enters = dice.nextBoolean();
            String plate = List.of("A", "B", "C", "D").get(dice.nextInt(4));
            if (enters) lot.enter(plate);
            else lot.leave(plate);
            String fault = broken(lot);
            if (fault != null) return "step " + n + ", " + (enters ? "enter " : "leave ") + plate + ": " + fault;
        }
        return steps + " steps without a fault";
    }

    public static void main(String[] args) {
        List<String> names = List.of("S1", "M1", "L1");
        System.out.println("Lot           " + firstFault(new Lot(names), 7, 1000));
        System.out.println("ForgetfulLot  " + firstFault(new ForgetfulLot(names), 7, 1000));
    }
}
