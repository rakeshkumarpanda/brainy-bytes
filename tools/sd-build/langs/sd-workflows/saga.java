//@note A step is a record with its name and two functions. Both functions may throw checked exceptions, so the compiler reminds us of the two bad endings. Failed is a no of the company, and NoAnswer is a broken line.
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Main {
    static class Failed extends Exception {
        Failed(String why) { super(why); }
    }

    static class NoAnswer extends Exception {
        NoAnswer(String why) { super(why); }
    }

    interface Forward { void run() throws Failed; }

    interface Back { void run() throws NoAnswer; }

    record Step(String name, Forward forward, Back back) {
        void book() throws Failed {
            forward.run();
        }

        /** Repeats the way back until it works, because an undo may never be given up. Returns the number of tries. */
        int undo() {
            for (int tries = 1; ; tries++) {
                try {
                    back.run();
                    return tries;
                } catch (NoAnswer e) {
                    // ask again
                }
            }
        }
    }

    /** Three companies. Each one has its own records, and there is no transaction across them. */
    static class Trip {
        final Map<String, String> booked = new LinkedHashMap<>();
        final boolean noCar;
        int hotelLineBad;

        Trip(boolean noCar, int hotelLineBad) {
            this.noCar = noCar;
            this.hotelLineBad = hotelLineBad;
        }

        void book(String what) throws Failed {
            if (what.equals("car") && noCar) throw new Failed("no car left");
            booked.put(what, "booked");
        }

        void cancel(String what) throws NoAnswer {
            if (what.equals("hotel") && hotelLineBad > 0) {
                hotelLineBad--;
                throw new NoAnswer("no answer from the hotel");
            }
            booked.put(what, "cancelled");               // doing it twice gives the same result
        }
    }

    /** Go forward, and on a failure undo what was done, last one first. */
    static String saga(List<Step> steps) {
        List<Step> done = new ArrayList<>();
        for (Step step : steps) {
            try {
                step.book();
                System.out.println("  done     " + step.name());
                done.add(step);
            } catch (Failed e) {
                System.out.println("  failed   " + step.name() + " because " + e.getMessage());
                for (Step old : done.reversed()) {
                    System.out.println("  undone   " + old.name() + " at try " + old.undo());
                }
                return "nothing booked";
            }
        }
        return "trip booked";
    }

    public static void main(String[] args) {
        for (Trip trip : List.of(new Trip(false, 0), new Trip(true, 2))) {
            List<Step> steps = new ArrayList<>();
            for (String name : List.of("flight", "hotel", "car")) {
                steps.add(new Step(name, () -> trip.book(name), () -> trip.cancel(name)));
            }
            System.out.println(saga(steps));
            List<String> records = new ArrayList<>();
            trip.booked.forEach((what, state) -> records.add(what + ": " + state));
            System.out.println("  records: " + records);
        }
    }
}
