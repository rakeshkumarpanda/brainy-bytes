// Program "lift" in Java, from the Brainy Bytes System Design subject.

import java.util.*;

public class lift {
    enum State { IDLE, UP, DOWN }

    /** One lift. Each step takes one time unit: it moves one floor, or opens the door, or stands still. */
    static class Lift {
        private int floor;
        private final int top;
        private State state = State.IDLE;
        private final TreeSet<Integer> calls = new TreeSet<>();

        Lift(int floor, int top) { this.floor = floor; this.top = top; }

        int floor() { return floor; }

        State state() { return state; }

        boolean call(int f) {
            if (f < 0 || f > top) return false;
            calls.add(f);
            return true;
        }

        private State choose() {
            Integer up = calls.higher(floor), down = calls.lower(floor);
            if (up == null && down == null) return State.IDLE;
            if (up == null) return State.DOWN;
            if (down == null) return State.UP;
            if (state != State.IDLE) return state;
            return up - floor < floor - down ? State.UP : State.DOWN;
        }

        String step() {
            if (calls.remove(floor)) {
                state = choose();
                return "open";
            }
            state = choose();
            if (state == State.UP) floor++;
            else if (state == State.DOWN) floor--;
            return state.name().toLowerCase();
        }
    }

    public static void main(String[] args) {
        Lift lift = new Lift(3, 9);
        for (int f : new int[] {5, 2, 8, 1}) lift.call(f);
        System.out.println("floor 12: " + (lift.call(12) ? "yes" : "no"));
        List<String> log = new ArrayList<>();
        int moved = 0;
        for (int t = 0; t < 40; t++) {
            if (t == 4) lift.call(6);                // somebody presses while the lift is moving
            String did = lift.step();
            if (did.equals("idle")) break;
            if (did.equals("open")) log.add(lift.floor() + "@" + t);
            else moved++;
        }
        System.out.println("stops: " + String.join(" ", log));
        System.out.println("floors moved: " + moved + " and now " + lift.state().name().toLowerCase());
    }
}
