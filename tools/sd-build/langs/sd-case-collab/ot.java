//@note A change is a record. Records cannot be changed, so rewrite returns a new one when the place moves. Java complains about a place behind the end of a text, so the method use looks first.
// Rewriting changes, and a test of every possible pair on a small text.
import java.util.ArrayList;
import java.util.List;

public class Main {
    enum Kind { INS, DEL, NONE }

    record Change(Kind kind, int p, String ch) {}

    static final Change NOTHING = new Change(Kind.NONE, 0, "");

    static String use(String text, Change change) {
        int p = Math.min(change.p(), text.length());                // a place behind the end means the end
        return switch (change.kind()) {
            case INS -> text.substring(0, p) + change.ch() + text.substring(p);
            case DEL -> text.substring(0, p) + text.substring(Math.min(p + 1, text.length()));
            case NONE -> text;
        };
    }

    /** mine was counted before other happened. Return a change that does the same afterwards. */
    static Change rewrite(Change mine, Change other, boolean otherFirst) {
        Kind kind = mine.kind();
        int p = mine.p(), q = other.p();
        if (kind == Kind.NONE || other.kind() == Kind.NONE) return mine;
        if (other.kind() == Kind.INS) {
            boolean moved = q < p || (q == p && (kind == Kind.DEL || otherFirst));
            return moved ? new Change(kind, p + 1, mine.ch()) : mine;
        }
        if (q < p) return new Change(kind, p - 1, mine.ch());
        if (kind == Kind.DEL && q == p) return NOTHING;             // it is gone already
        return mine;
    }

    public static void main(String[] args) {
        String text = "abc";
        List<Change> changes = new ArrayList<>();
        for (int p = 0; p <= 3; p++) {
            for (String ch : List.of("X", "Y")) changes.add(new Change(Kind.INS, p, ch));
        }
        for (int p = 0; p < 3; p++) changes.add(new Change(Kind.DEL, p, ""));

        int plain = 0, clever = 0;
        for (Change a : changes) {                                  // Asha
            for (Change b : changes) {                              // Ben, at the same moment
                if (!use(use(text, a), b).equals(use(use(text, b), a))) plain++;
                String atAsha = use(use(text, a), rewrite(b, a, true));
                String atBen = use(use(text, b), rewrite(a, b, false));
                if (!atAsha.equals(atBen)) clever++;
            }
        }
        System.out.println(changes.size() * changes.size() + " pairs of changes");
        System.out.println("screens differ without rewriting: " + plain);
        System.out.println("screens differ with rewriting:    " + clever);
    }
}
