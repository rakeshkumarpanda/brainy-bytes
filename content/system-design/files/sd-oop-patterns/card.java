// 8.13 Object oriented design and patterns
// Program "card" in Java, from the Brainy Bytes System Design subject.
// Run it with java card.java (Java 21 or newer).

// The same card as an object. The number and the rules for it live in one place.
class LunchCard {
    final String owner;
    private int cents = 0;

    LunchCard(String owner, int cents) {
        this.owner = owner;
        if (cents != 0) topUp(cents);
    }

    int cents() {
        return cents;
    }

    void topUp(int amount) {
        if (amount <= 0) throw new IllegalArgumentException("load an amount above zero");
        cents += amount;
    }

    boolean pay(int amount) {
        if (amount <= 0) throw new IllegalArgumentException("pay an amount above zero");
        if (amount > cents) return false;
        cents -= amount;
        return true;
    }
}

public class Main {
    public static void main(String[] args) {
        var mira = new LunchCard("Mira", 1200);
        var tom = new LunchCard("Tom", 500);
        System.out.println("first lunch:  " + mira.pay(650) + " " + mira.cents());
        System.out.println("second lunch: " + mira.pay(650) + " " + mira.cents());
        System.out.println("Tom still has " + tom.cents());
        try {
            mira.topUp(-900);
        } catch (IllegalArgumentException e) {
            System.out.println("refused:      " + e.getClass().getSimpleName());
        }
        // mira.cents = 9999;      the compiler says: cents has private access in LunchCard
        System.out.println("at the end:   " + mira.cents());
    }
}
