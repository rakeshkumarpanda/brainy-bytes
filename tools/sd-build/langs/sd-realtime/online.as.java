//== starter
record Sign(int second, String person, String device) {}
// One line of the result. The tests print it with toString.
record Count(String person, int devices) {
    public String toString() {
        return "(" + person + ", " + devices + ")";
    }
}

static List<Count> online(List<Sign> signs, int now, int patience) {
    // your code here
    return List.of(new Count("?", 0));
}
//== solution
record Sign(int second, String person, String device) {}
// One line of the result. The tests print it with toString.
record Count(String person, int devices) {
    public String toString() {
        return "(" + person + ", " + devices + ")";
    }
}

record Device(String person, String device) {}

static List<Count> online(List<Sign> signs, int now, int patience) {
    Map<Device, Integer> last = new HashMap<>();
    for (Sign sign : signs) {
        if (sign.second() <= now) last.merge(new Device(sign.person(), sign.device()), sign.second(), Math::max);
    }
    Map<String, Integer> count = new TreeMap<>();               // sorted by the name
    for (Device device : last.keySet()) {
        if (now - last.get(device) < patience) count.merge(device.person(), 1, Integer::sum);
    }
    List<Count> result = new ArrayList<>();
    count.forEach((person, devices) -> result.add(new Count(person, devices)));
    return result;
}
//== tests
online(List.of(new Sign(0, "asha", "phone"), new Sign(5, "asha", "laptop"), new Sign(5, "ben", "phone")), 10, 25)
online(List.of(new Sign(0, "asha", "phone"), new Sign(20, "asha", "laptop"), new Sign(5, "ben", "phone")), 30, 25)
online(List.of(new Sign(20, "ben", "phone"), new Sign(0, "ben", "phone")), 30, 25)
online(List.of(new Sign(50, "ben", "phone")), 30, 25)
online(List.of(), 30, 25)
