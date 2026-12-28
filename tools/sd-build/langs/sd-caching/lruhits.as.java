//== starter
static int lruHits(List<String> reads, int size) {
    // your code here
    return -1;
}
//== solution
static int lruHits(List<String> reads, int size) {
    if (size == 0) return 0;
    LinkedHashMap<String, Boolean> cache = new LinkedHashMap<>(16, 0.75f, true);   // true: keep the order of use
    int hits = 0;
    for (String key : reads) {
        if (cache.get(key) != null) {
            hits++;                                     // get() has moved the key to the back
        } else {
            if (cache.size() == size) cache.remove(cache.keySet().iterator().next());
            cache.put(key, true);
        }
    }
    return hits;
}
//== tests
lruHits(List.of("ABCADEA".split("")), 3)
lruHits(List.of("AABABCDABEFAB".split("")), 3)
lruHits(List.of("ABAB".split("")), 1)
lruHits(List.of("AAAA".split("")), 0)
