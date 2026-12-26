// Program "payment" in Java, from the Brainy Bytes System Design subject.

import java.util.List;

public class Main {
    /** The promise: take the money and return true, or change nothing and return false. */
    interface Payment {
        boolean pay(int cents);
    }

    static class LunchCard implements Payment {
        private int cents;

        LunchCard(int cents) { this.cents = cents; }

        public boolean pay(int cents) {
            if (cents > this.cents) return false;
            this.cents -= cents;
            return true;
        }
    }

    static class Voucher implements Payment {
        private boolean used = false;

        public boolean pay(int cents) {
            if (used || cents > 700) return false;
            used = true;
            return true;
        }
    }

    static String buy(String name, int cents, List<Payment> ways) {
        for (Payment way : ways)
            if (way.pay(cents)) return name + ": paid with " + way.getClass().getSimpleName();
        return name + ": please pay in cash";
    }

    public static void main(String[] args) {
        List<Payment> ways = List.of(new Voucher(), new LunchCard(1000));
        System.out.println(buy("soup", 450, ways));
        System.out.println(buy("fish", 650, ways));
        System.out.println(buy("rice", 500, ways));
    }
}
