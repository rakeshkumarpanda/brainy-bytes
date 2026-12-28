//@varies The random numbers are others than those of Python, so the sales and the sums differ from the text. The seed is chosen so that again four sales lie at midnight and the last one left is at minute 14,400.
// The debug round. The report of single days does not fit the report of the month. The program is given, the fault is not.
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.stream.IntStream;

public class Main {
    record Sale(int minute, int cents) {}                                // minute since the start of the month

    static int dayReport(List<Sale> sales, int day) {
        int start = day * 1440, end = (day + 1) * 1440;
        return sales.stream().filter(s -> start <= s.minute() && s.minute() <= end).mapToInt(Sale::cents).sum();
    }

    static int monthReport(List<Sale> sales) {
        return sales.stream().mapToInt(Sale::cents).sum();
    }

    static int allDays(List<Sale> sales) {
        return IntStream.range(0, 30).map(day -> dayReport(sales, day)).sum();
    }

    static boolean wrong(List<Sale> sales) {                             // the complaint, written as a question with yes or no
        return allDays(sales) != monthReport(sales);
    }

    public static void main(String[] args) {
        var random = new Random(142);
        var sales = new ArrayList<Sale>();
        for (int i = 0; i < 4000; i++) sales.add(new Sale(random.nextInt(30 * 1440), 100 + random.nextInt(8900)));
        System.out.println("month: " + monthReport(sales) + "  sum of days: " + allDays(sales));

        List<Sale> small = sales;
        int looks = 0;
        while (small.size() > 1) {                                       // cut in half while one half still shows the fault
            int half = small.size() / 2;
            var first = small.subList(0, half);
            small = wrong(first) ? first : small.subList(half, small.size());
            looks++;
        }
        int minute = small.getFirst().minute(), day = minute / 1440;
        System.out.println("after " + looks + " cuts one sale is left: (" + minute + ", " + small.getFirst().cents() + ")"
                + "  minute " + minute + " = " + day + " x 1440 + " + minute % 1440);
        System.out.println("day " + (day - 1) + " counts " + dayReport(small, day - 1) + "  day " + day + " counts " + dayReport(small, day));
        System.out.println("sales at midnight in all: " + sales.stream().filter(s -> s.minute() % 1440 == 0).count());
    }
}
