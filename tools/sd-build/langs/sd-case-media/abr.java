//@note A player is an object with one method that gets the speed and the buffer and returns a size. The interface DoubleBinaryOperator of Java has exactly this form, so a lambda is enough for each of the three.
// Three players watch the same film over the same bad line. Each piece lasts 4 seconds.
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.DoubleBinaryOperator;

public class Main {
    static final int[] LINE = {7, 7, 5, 1, 1, 1, 7, 7, 1, 1, 7};      // megabit per second while piece number n is loading
    static final double[] SIZES = {1, 2.5, 5};                        // megabit for each second of film

    record Result(double stop, List<Double> shown) {}

    static double bySpeed(double speed, double buffer) {
        double best = SIZES[0];
        for (double size : SIZES) {
            if (size <= 0.8 * speed) best = size;
        }
        return best;
    }

    static double byBuffer(double speed, double buffer) {
        return buffer < 8 ? SIZES[0] : buffer < 14 ? SIZES[1] : SIZES[2];
    }

    static Result watch(DoubleBinaryOperator choose) {
        double buffer = 0, speed = 0, stop = 0;
        List<Double> shown = new ArrayList<>();
        for (int n = 0; n < LINE.length; n++) {
            double size = choose.applyAsDouble(speed, buffer);
            double load = 4 * size / LINE[n];                         // seconds until the piece is here
            if (n > 0) {                                              // the wait before the first picture is not counted
                stop += Math.max(0, load - buffer);
                buffer = Math.max(0, buffer - load);
            }
            buffer = Math.min(buffer + 4, 20);
            speed = LINE[n];
            shown.add(size);
        }
        return new Result(stop, shown);
    }

    public static void main(String[] args) {
        Map<String, DoubleBinaryOperator> players = new LinkedHashMap<>();
        players.put("stubborn", (speed, buffer) -> 5);
        players.put("by_speed", Main::bySpeed);
        players.put("by_buffer", Main::byBuffer);
        players.forEach((name, choose) -> {
            Result r = watch(choose);
            double average = r.shown().stream().mapToDouble(size -> size).average().orElse(0);
            System.out.printf("%-9s stands still %4.1f s, average %.1f megabit%n", name, r.stop(), average);
            System.out.print("         ");
            for (double size : r.shown()) System.out.print(" " + size);
            System.out.println();
        });
    }
}
