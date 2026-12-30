//== starter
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
    // your code here
    return List.of();
}

static String mode(Map<String, Map<String, Object>> old, Map<String, Map<String, Object>> fresh) {
    // your code here
    return "NONE";
}
//== solution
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
//== tests
breaks(Map.of("id", field("int")), Map.of("id", field("int"), "city", field("string"), "age", field("int")))
breaks(Map.of("id", field("int")), Map.of("id", field("string"), "city", field("string", null)))
mode(Map.of("id", field("int")), Map.of("id", field("int"), "city", field("string", "")))
mode(Map.of("id", field("int"), "mail", field("string")), Map.of("id", field("int")))
mode(Map.of("id", field("int")), Map.of("id", field("int"), "mail", field("string")))
mode(Map.of("name", field("string")), Map.of("full_name", field("string")))
