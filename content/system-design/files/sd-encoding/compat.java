// 3.4 Encoding and schema evolution
// Program "compat" in Java, from the Brainy Bytes System Design subject.
// Run it with java compat.java (Java 21 or newer).

// Which programs must be updated first? We try every pair of writer and reader.
import java.util.LinkedHashMap;
import java.util.Map;

public class Main {
    record Field(String kind, boolean hasDefault) {}

    static final Field INT = new Field("int", false), TEXT = new Field("string", false);

    /** Says why the reader cannot use the data of the writer, or null if it can. */
    static String problem(Map<String, Field> writer, Map<String, Field> reader) {
        for (String name : reader.keySet()) {
            Field wanted = reader.get(name), written = writer.get(name);
            if (written == null) {
                if (!wanted.hasDefault()) return name + " is missing and has no default";
            } else if (!written.kind().equals(wanted.kind())) {
                return name + " was " + written.kind() + ", now " + wanted.kind();
            }
        }
        return null;
    }

    public static void main(String[] args) {
        Map<String, Field> v1 = Map.of("id", INT, "email", TEXT);
        Map<String, Map<String, Field>> changes = new LinkedHashMap<>();
        changes.put("add city with a default", Map.of("id", INT, "email", TEXT, "city", new Field("string", true)));
        changes.put("add city without a default", Map.of("id", INT, "email", TEXT, "city", TEXT));
        changes.put("remove email", Map.of("id", INT));
        changes.put("rename email to mail", Map.of("id", INT, "mail", TEXT));
        changes.put("change id to a string", Map.of("id", TEXT, "email", TEXT));

        for (String change : changes.keySet()) {
            Map<String, Field> v2 = changes.get(change);
            boolean backward = problem(v1, v2) == null;         // new reader, old data
            boolean forward = problem(v2, v1) == null;          // old reader, new data
            String result = switch (backward + " " + forward) {
                case "true true" -> "full      any order";
                case "true false" -> "backward  readers first";
                case "false true" -> "forward   writers first";
                default -> "none      needs a plan";
            };
            System.out.printf("%-27s %s%n", change, result);
        }
    }
}
