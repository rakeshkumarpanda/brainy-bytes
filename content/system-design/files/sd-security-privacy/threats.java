// 7.8 Security and privacy architecture
// Program "threats" in Java, from the Brainy Bytes System Design subject.
// Run it with java threats.java (Java 21 or newer).

// From a drawing to a list of questions: every part, every kind of threat that fits it, the most exposed parts first.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

public class Main {
    enum Threat { SPOOFING, TAMPERING, REPUDIATION, DISCLOSURE, DENIAL, PRIVILEGE }

    enum Kind {
        PERSON(Threat.SPOOFING, Threat.REPUDIATION),
        PROCESS(Threat.values()),
        STORE(Threat.TAMPERING, Threat.REPUDIATION, Threat.DISCLOSURE, Threat.DENIAL),
        FLOW(Threat.TAMPERING, Threat.DISCLOSURE, Threat.DENIAL);

        final List<Threat> threats;

        Kind(Threat... threats) {
            this.threats = List.of(threats);
        }
    }

    /** outside: does it touch the outside world (0 or 1). harm: how bad is a loss (1 to 3). */
    record Part(String name, Kind kind, int outside, int harm) {
        int weight() {
            return harm * (1 + outside);
        }
    }

    public static void main(String[] args) {
        var parts = new ArrayList<>(List.of(
                new Part("customer", Kind.PERSON, 0, 2), new Part("customer to app", Kind.FLOW, 1, 3),
                new Part("app", Kind.PROCESS, 1, 3), new Part("app to database", Kind.FLOW, 0, 3),
                new Part("database", Kind.STORE, 0, 3), new Part("test copy of the data", Kind.STORE, 1, 3)));
        parts.sort(Comparator.comparing(Part::weight).thenComparing(Part::name).reversed());
        System.out.println("questions in all: " + parts.stream().mapToInt(p -> p.kind().threats.size()).sum());
        for (var part : parts) {
            var names = part.kind().threats.stream().map(t -> t.name().toLowerCase()).toList();
            System.out.println(part.weight() + "  " + part.name() + ": " + String.join(", ", names));
        }
    }
}
