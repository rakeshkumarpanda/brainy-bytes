//== starter
// Long and not long, because an entry can be null.
static List<Long> makeIds(List<Integer> times, int machine, int patience) {
    // your code here
    return new ArrayList<>();
}

static List<Long> lastThree(List<Long> ids) {
    return ids.subList(Math.max(0, ids.size() - 3), ids.size());
}
//== solution
// Long and not long, because an entry can be null.
static List<Long> makeIds(List<Integer> times, int machine, int patience) {
    long last = -1;
    int counter = 0;
    List<Long> out = new ArrayList<>();
    for (int now : times) {
        if (last - now > patience) {
            out.add(null);
            continue;
        }
        if (now > last) {
            last = now;
            counter = 0;
        } else {
            counter++;
            if (counter == 16) {
                last++;
                counter = 0;
            }
        }
        out.add(last * 1024 + machine * 16 + counter);
    }
    return out;
}

static List<Long> lastThree(List<Long> ids) {
    return ids.subList(Math.max(0, ids.size() - 3), ids.size());
}
//== tests
makeIds(List.of(5, 5, 6), 3, 0)
makeIds(List.of(10, 8, 10), 0, 5)
makeIds(List.of(10, 2, 11), 0, 5)
lastThree(makeIds(Collections.nCopies(18, 1), 1, 1))
new HashSet<>(makeIds(Collections.nCopies(100, 1), 1, 99)).size()
