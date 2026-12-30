// 6.6 Anatomy of a production service
// Program "layers" in Java, from the Brainy Bytes System Design subject.
// Run it with java layers.java (Java 21 or newer).

// One order through three layers. Each layer has its own words for what goes wrong.
public class Main {
    static class SoldOut extends Exception {
        SoldOut(String text) { super(text); }
    }
    static class StorageDown extends Exception {
        StorageDown(String text) { super(text); }
    }

    static class Repository {                                   // knows how tickets are stored
        private int left;
        private final boolean broken;

        Repository(int left, boolean broken) {
            this.left = left;
            this.broken = broken;
        }

        int ticketsLeft() throws StorageDown {
            if (broken) throw new StorageDown("no answer from the database");
            return left;
        }

        void saveOrder(int quantity) { left -= quantity; }
    }

    static class TicketService {                                // knows the rules of the business
        private final Repository repo;

        TicketService(Repository repo) { this.repo = repo; }

        int order(int quantity) throws SoldOut, StorageDown {
            int left = repo.ticketsLeft();
            if (quantity > left) throw new SoldOut("wanted " + quantity + ", left " + left);
            repo.saveOrder(quantity);
            return left - quantity;
        }
    }

    static String handler(TicketService service, String quantity) {             // knows HTTP, and nothing else
        if (quantity == null || !quantity.matches("[0-9]+")) return "400 quantity is missing or not a number";
        try {
            return "201 order accepted, " + service.order(Integer.parseInt(quantity)) + " left";
        } catch (SoldOut e) {
            return "409 not enough tickets: " + e.getMessage();
        } catch (StorageDown e) {
            return "503 please try again later";
        }
    }

    public static void main(String[] args) {
        var service = new TicketService(new Repository(3, false));
        for (String quantity : new String[] {"2", "2", null, "1"}) {
            String form = quantity == null ? "{}" : "{quantity: " + quantity + "}";
            System.out.println(form + " -> " + handler(service, quantity));
        }
        System.out.println("database down -> " + handler(new TicketService(new Repository(3, true)), "1"));
    }
}
