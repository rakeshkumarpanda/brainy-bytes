// Program "park" in Java, from the Brainy Bytes System Design subject.

import java.util.*;

public class park {
    enum Kind { BIKE(1), CAR(2), VAN(3); final int need; Kind(int need) { this.need = need; } }

    record Spot(String name, int size) {}

    record Ticket(String plate, Spot spot, int since) {}

    interface Fee { int cents(int minutes); }

    /** First started hour 300 cents, each further one 200, at most 2000 for a day of 24 hours. */
    static class HourlyFee implements Fee {
        public int cents(int minutes) {
            int m = Math.max(minutes, 1), days = m / 1440, hours = (m % 1440 + 59) / 60;
            int today = hours == 0 ? 0 : Math.min(2000, 300 + 200 * (hours - 1));
            return days * 2000 + today;
        }
    }

    static class ParkingLot {
        private final List<Spot> free;
        private final Map<String, Ticket> tickets = new HashMap<>();
        private final Fee fee;

        ParkingLot(List<Spot> spots, Fee fee) {
            this.free = new ArrayList<>(spots);
            this.free.sort(Comparator.comparingInt(Spot::size));
            this.fee = fee;
        }

        Optional<Ticket> enter(String plate, Kind kind, int now) {
            if (tickets.containsKey(plate)) return Optional.empty();
            for (Spot spot : free) {
                if (spot.size() >= kind.need) {
                    free.remove(spot);
                    Ticket ticket = new Ticket(plate, spot, now);
                    tickets.put(plate, ticket);
                    return Optional.of(ticket);
                }
            }
            return Optional.empty();
        }

        OptionalInt leave(String plate, int now) {
            Ticket ticket = tickets.remove(plate);
            if (ticket == null) return OptionalInt.empty();
            free.add(ticket.spot());
            free.sort(Comparator.comparingInt(Spot::size));
            return OptionalInt.of(fee.cents(now - ticket.since()));
        }
    }

    static String show(Optional<Ticket> t) { return t.map(x -> "spot " + x.spot().name()).orElse("no"); }

    public static void main(String[] args) {
        ParkingLot lot = new ParkingLot(List.of(new Spot("L1", 3), new Spot("M1", 2), new Spot("S1", 1), new Spot("M2", 2)), new HourlyFee());
        System.out.println("B7 bike: " + show(lot.enter("B7", Kind.BIKE, 0)));
        System.out.println("C1 car: " + show(lot.enter("C1", Kind.CAR, 5)));
        System.out.println("C2 car: " + show(lot.enter("C2", Kind.CAR, 10)));
        System.out.println("C3 car: " + show(lot.enter("C3", Kind.CAR, 20)));
        System.out.println("V9 van: " + show(lot.enter("V9", Kind.VAN, 30)));
        System.out.println("C1 car: " + show(lot.enter("C1", Kind.CAR, 31)));
        System.out.println("C3 pays " + lot.leave("C3", 115).getAsInt());
        System.out.println("C3 again: " + (lot.leave("C3", 116).isEmpty() ? "no" : "yes"));
        System.out.println("V9 van: " + show(lot.enter("V9", Kind.VAN, 120)));
        System.out.println("V9 pays " + lot.leave("V9", 120 + 1440 + 61).getAsInt());
    }
}
