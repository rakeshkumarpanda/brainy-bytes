// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "breaking" in Java, from the Brainy Bytes System Design subject.
// Run it with java breaking.java (Java 21 or newer).

// A tiny guard for an API. It compares two versions of the contract and names every change that can break a client.
import java.util.ArrayList;
import java.util.List;

public class Main {
    record Field(String name, String type, boolean needed) {
        Field(String name, String type) {
            this(name, type, false);
        }
    }

    record Contract(List<Field> request, List<Field> answer) {}

    record Change(boolean breaks, String text) {}

    static Field find(List<Field> fields, String name) {
        for (Field field : fields) {
            if (field.name().equals(name)) return field;
        }
        return null;
    }

    static List<Change> compare(Contract before, Contract after) {
        List<Change> found = new ArrayList<>();
        for (Field field : after.request()) {
            Field old = find(before.request(), field.name());
            if (old == null) {
                found.add(new Change(field.needed(), "request: new field " + field.name() + (field.needed() ? ", required" : ", optional")));
            } else if (field.needed() && !old.needed()) {
                found.add(new Change(true, "request: " + field.name() + " became required"));
            }
        }
        for (Field field : before.answer()) {
            Field now = find(after.answer(), field.name());
            if (now == null) {
                found.add(new Change(true, "answer: " + field.name() + " is gone"));
            } else if (!now.type().equals(field.type())) {
                found.add(new Change(true, "answer: " + field.name() + " was " + field.type() + ", is " + now.type()));
            }
        }
        for (Field field : after.answer()) {
            if (find(before.answer(), field.name()) == null) {
                found.add(new Change(false, "answer: new field " + field.name()));
            }
        }
        return found;
    }

    public static void main(String[] args) {
        Contract before = new Contract(
                List.of(new Field("cups", "int", true), new Field("note", "text", false)),
                List.of(new Field("id", "int"), new Field("state", "text"), new Field("verified", "bool")));
        Contract after = new Contract(
                List.of(new Field("cups", "int", true), new Field("note", "text", false), new Field("town", "text", true), new Field("gift", "bool", false)),
                List.of(new Field("id", "text"), new Field("state", "text"), new Field("status", "text")));
        List<Change> changes = compare(before, after);
        for (Change change : changes) {
            System.out.println((change.breaks() ? "BREAKS " : "ok     ") + change.text());
        }
        System.out.println("the build " + (changes.stream().anyMatch(Change::breaks) ? "stops" : "goes on"));
    }
}
