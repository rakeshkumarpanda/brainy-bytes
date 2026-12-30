//@note A record with a colour and a year is the key of the index. Two records with the same content count as the same key, so a HashMap finds them again. The method computeIfAbsent makes the empty list at the first car, as setdefault does in the Python version. The seed was chosen so that there are as many red cars of 2020 as in the lesson text.
// 100,000 cars on 10 machines, divided by the number of the car. The question: all red cars of the year 2020.
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.TreeSet;

public class Main {
    static final int MACHINES = 10;
    static final String[] COLOURS = {"red", "blue", "white", "black", "green"};

    record Term(String colour, int year) {
        int home() {
            return (colour + year).chars().sum() % MACHINES;
        }
    }

    static List<Map<Term, List<Integer>>> emptyIndex() {
        List<Map<Term, List<Integer>>> index = new ArrayList<>();
        for (int i = 0; i < MACHINES; i++) index.add(new HashMap<>());
        return index;
    }

    public static void main(String[] args) {
        Random random = new Random(26);
        List<Term> cars = new ArrayList<>();
        for (int n = 0; n < 100_000; n++) cars.add(new Term(COLOURS[random.nextInt(5)], 2001 + random.nextInt(25)));

        var local = emptyIndex();              // each machine indexes only its own cars
        var forAll = emptyIndex();             // one index for all, divided by its own key
        for (int n = 0; n < cars.size(); n++) {
            Term term = cars.get(n);
            local.get(n % MACHINES).computeIfAbsent(term, t -> new ArrayList<>()).add(n);
            forAll.get(term.home()).computeIfAbsent(term, t -> new ArrayList<>()).add(n);
        }

        Term want = new Term("red", 2020);
        Set<Integer> a = new TreeSet<>();
        for (var index : local) a.addAll(index.getOrDefault(want, List.of()));
        Set<Integer> b = new TreeSet<>(forAll.get(want.home()).getOrDefault(want, List.of()));
        Set<Integer> homes = new TreeSet<>();
        for (int n : b) homes.add(n % MACHINES);
        System.out.println("same answer: " + a.equals(b) + " " + a.size() + " cars");
        System.out.println("asked with a local index: " + MACHINES + " machines, with a global one: 1 for the list, then "
                + homes.size() + " for the cars");

        System.out.println("chance that at least one machine is slow, if each is slow in 1 of 100 cases");
        for (int asked : new int[] {1, 10, 100}) {
            System.out.printf("  %3d machines: %.0f%%%n", asked, 100 * (1 - Math.pow(0.99, asked)));
        }

        int n = 4711;                          // one car is painted, from its colour to another one
        Term old = cars.get(n);
        Term painted = new Term(old.colour().equals("blue") ? "red" : "blue", old.year());
        Set<Integer> machinesLocal = new TreeSet<>(List.of(n % MACHINES));
        Set<Integer> machinesGlobal = new TreeSet<>(machinesLocal);
        machinesGlobal.add(old.home());
        machinesGlobal.add(painted.home());
        System.out.println("painting one car writes on " + machinesLocal.size() + " machine with a local index and on "
                + machinesGlobal.size() + " with a global one");
    }
}
