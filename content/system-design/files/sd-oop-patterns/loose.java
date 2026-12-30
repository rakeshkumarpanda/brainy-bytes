// 8.13 Object oriented design and patterns
// Program "loose" in Java, from the Brainy Bytes System Design subject.
// Run it with java loose.java (Java 21 or newer).

// A lunch card as open data. Three places in the program change it, and each one looks right on its own.
public class Main {
    static class Card {
        String owner;
        int cents;
    }

    static void canteen(Card card) {                      // file Canteen.java
        if (card.cents > 0) card.cents -= 650;
    }

    static void kiosk(Card card) {                        // file Kiosk.java
        if (card.cents >= 250) card.cents -= 250;
    }

    static void correction(Card card, int cents) {        // file Office.java
        card.cents += cents;
    }

    public static void main(String[] args) {
        Card card = new Card();
        card.owner = "Mira";
        card.cents = 1200;
        canteen(card);
        System.out.println("after lunch:        " + card.cents);
        canteen(card);
        System.out.println("after second lunch: " + card.cents);
        correction(card, -900);                           // meant as plus 900
        System.out.println("after correction:   " + card.cents);
    }
}
