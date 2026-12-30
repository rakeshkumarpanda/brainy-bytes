// 8.13 Object oriented design and patterns
// Program "lsp" in Java, from the Brainy Bytes System Design subject.
// Run it with java lsp.java (Java 21 or newer).

// One test for the promise of a card, run against every kind of card.
import java.util.List;
import java.util.function.IntFunction;

public class Main {
    static class Card {
        protected int cents;

        Card(int cents) { this.cents = cents; }

        /** Returns true and takes the money, or returns false and changes nothing. */
        boolean pay(int amount) {
            if (amount > cents) return false;
            cents -= amount;
            return true;
        }
    }

    static class BonusCard extends Card {                     // keeps the promise and adds something
        int points = 0;

        BonusCard(int cents) { super(cents); }

        @Override
        boolean pay(int amount) {
            boolean ok = super.pay(amount);
            if (ok) points += amount / 100;
            return ok;
        }
    }

    static class WeekdayCard extends Card {                   // asks for more than the promise says
        WeekdayCard(int cents) { super(cents); }

        @Override
        boolean pay(int amount) {
            if (amount > 500) throw new IllegalStateException("only small amounts");
            return super.pay(amount);
        }
    }

    static class CreditCard extends Card {                    // gives less than the promise says
        CreditCard(int cents) { super(cents); }

        @Override
        boolean pay(int amount) {
            cents -= amount;
            return cents >= 0;
        }
    }

    static String check(Card card) {
        if (!card.pay(650) || card.cents != 350) return "took the wrong amount";
        if (card.pay(650)) return "said yes without money";
        if (card.cents != 350) return "said no and took the money";
        return "keeps the promise";
    }

    public static void main(String[] args) {
        List<IntFunction<Card>> kinds = List.of(Card::new, BonusCard::new, WeekdayCard::new, CreditCard::new);
        for (IntFunction<Card> make : kinds) {
            Card card = make.apply(1000);
            String result;
            try {
                result = check(card);
            } catch (IllegalStateException e) {
                result = "stops the caller: " + e.getMessage();
            }
            System.out.printf("%-12s%s%n", card.getClass().getSimpleName(), result);
        }
    }
}
