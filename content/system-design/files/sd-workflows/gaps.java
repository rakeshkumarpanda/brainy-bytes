// 5.3 Sagas, durable execution, event sourcing and CQRS
// Program "gaps" in Java, from the Brainy Bytes System Design subject.
// Run it with java gaps.java (Java 21 or newer).

public class Main {
    static class Account {
        int rupees;
        int waiting = 0;

        Account(int rupees) {
            this.rupees = rupees;
        }
    }

    static String spend(Account account, int rupees) {
        int free = account.rupees - account.waiting;
        if (free < rupees) return "refused";
        account.rupees -= rupees;
        return "allowed";
    }

    static String moneySeenTooEarly() {
        Account a = new Account(100);
        a.rupees += 700;                         // saga 1, step 1: a refund is paid in
        String second = spend(a, 500);           // saga 2 sees the money and spends it
        a.rupees -= 700;                         // saga 1 fails later and takes the refund back
        return second + " " + a.rupees;
    }

    static int oldValueWrittenBack() {
        Account a = new Account(1000);
        int before = a.rupees;                   // saga 1 remembers what it found
        a.rupees -= 700;                         // saga 1, step 1
        spend(a, 100);                           // saga 2 buys something and succeeds
        a.rupees = before;                       // saga 1 undoes by writing the old value
        return a.rupees;
    }

    static String withAMark() {
        Account a = new Account(100);
        a.rupees += 700;
        a.waiting += 700;                        // the money is there, and nobody may use it yet
        String second = spend(a, 500);
        a.rupees -= 700;
        a.waiting -= 700;
        return second + " " + a.rupees;
    }

    public static void main(String[] args) {
        System.out.println("seen too early:     saga 2 was " + moneySeenTooEarly() + " rupees left");
        System.out.println("old value put back: " + oldValueWrittenBack() + " rupees, but 1000 - 100 = 900");
        System.out.println("with a mark:        saga 2 was " + withAMark() + " rupees left");
    }
}
