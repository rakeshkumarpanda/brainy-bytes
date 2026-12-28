//@note The list of Java has other doors than the one of Python: addAll in place of extend, and add with a place in place of the plus sign. Every class that is a Collection has a method clear, so the last line asks whether each object is one.
// A list that counts how many dishes were ever added. First by inheritance, then by composition.
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

public class Main {
    static class CountingList extends ArrayList<String> {
        int added = 0;

        @Override
        public boolean add(String dish) {
            added++;
            return super.add(dish);
        }
    }

    static class Menu {
        private final List<String> dishes = new ArrayList<>();
        private int added = 0;

        void add(String dish) {
            added++;
            dishes.add(dish);
        }

        void addAll(List<String> more) {
            for (String dish : more) add(dish);
        }

        int size() { return dishes.size(); }

        int added() { return added; }
    }

    public static void main(String[] args) {
        var a = new CountingList();
        a.add("soup");
        //@ This door of ArrayList does not pass through our method add.
        a.addAll(List.of("rice", "fish"));
        a.add(3, "cake");                        // at place 3, which is another door
        System.out.println("inheritance: holds " + a.size() + " and counted " + a.added);

        var b = new Menu();
        b.add("soup");
        b.addAll(List.of("rice", "fish", "cake"));
        System.out.println("composition: holds " + b.size() + " and counted " + b.added());
        Object first = a, second = b;
        System.out.println("can somebody clear it: " + (first instanceof Collection) + " " + (second instanceof Collection));
    }
}
