// 3.4 Encoding and schema evolution
// Assignment: Find the changes that break a reader. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-evolve.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// A field is a Map with the name type and, if there is one, the name default.
static Map<String, Object> field(String type) {
    return Map.of("type", type);
}

static Map<String, Object> field(String type, Object standard) {
    Map<String, Object> field = new HashMap<>(field(type));
    field.put("default", standard);               // a HashMap can hold null, and Map.of cannot
    return field;
}

static List<String> breaks(Map<String, Map<String, Object>> writer, Map<String, Map<String, Object>> reader) {
    List<String> bad = new ArrayList<>();
    for (String name : reader.keySet()) {
        Map<String, Object> field = reader.get(name);
        if (!writer.containsKey(name)) {
            if (!field.containsKey("default")) bad.add(name);
        } else if (!writer.get(name).get("type").equals(field.get("type"))) {
            bad.add(name);
        }
    }
    Collections.sort(bad);
    return bad;
}

static String mode(Map<String, Map<String, Object>> old, Map<String, Map<String, Object>> fresh) {
    boolean backward = breaks(old, fresh).isEmpty();
    boolean forward = breaks(fresh, old).isEmpty();
    if (backward && forward) return "FULL";
    if (backward) return "BACKWARD";
    return forward ? "FORWARD" : "NONE";
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("breaks(Map.of(\"id\", field(\"int\")), Map.of(\"id\", field(\"int\"), \"city\", field(\"string\"), \"age\", field(\"int\")))", "[age, city]", () -> breaks(Map.of("id", field("int")), Map.of("id", field("int"), "city", field("string"), "age", field("int"))));
        check("breaks(Map.of(\"id\", field(\"int\")), Map.of(\"id\", field(\"string\"), \"city\", field(\"string\", null)))", "[id]", () -> breaks(Map.of("id", field("int")), Map.of("id", field("string"), "city", field("string", null))));
        check("mode(Map.of(\"id\", field(\"int\")), Map.of(\"id\", field(\"int\"), \"city\", field(\"string\", \"\")))", "FULL", () -> mode(Map.of("id", field("int")), Map.of("id", field("int"), "city", field("string", ""))));
        check("mode(Map.of(\"id\", field(\"int\"), \"mail\", field(\"string\")), Map.of(\"id\", field(\"int\")))", "BACKWARD", () -> mode(Map.of("id", field("int"), "mail", field("string")), Map.of("id", field("int"))));
        check("mode(Map.of(\"id\", field(\"int\")), Map.of(\"id\", field(\"int\"), \"mail\", field(\"string\")))", "FORWARD", () -> mode(Map.of("id", field("int")), Map.of("id", field("int"), "mail", field("string"))));
        check("mode(Map.of(\"name\", field(\"string\")), Map.of(\"full_name\", field(\"string\")))", "NONE", () -> mode(Map.of("name", field("string")), Map.of("full_name", field("string"))));
    }
}
