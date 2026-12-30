//== starter
record Offer(int price, int number, int shares) {}

record Trade(int number, int shares, int price) {
    @Override public String toString() { return "(" + number + ", " + shares + ", " + price + ")"; }
}

static List<Trade> buy(List<Offer> sells, int shares, int limit) {
    // your code here
    return List.of();
}
//== solution
record Offer(int price, int number, int shares) {}

record Trade(int number, int shares, int price) {
    @Override public String toString() { return "(" + number + ", " + shares + ", " + price + ")"; }
}

static List<Trade> buy(List<Offer> sells, int shares, int limit) {
    List<Trade> trades = new ArrayList<>();
    List<Offer> sorted = new ArrayList<>(sells);
    sorted.sort(Comparator.comparingInt(Offer::price).thenComparingInt(Offer::number));
    for (Offer offer : sorted) {
        if (offer.price() > limit || shares == 0) break;
        int n = Math.min(shares, offer.shares());
        trades.add(new Trade(offer.number(), n, offer.price()));
        shares -= n;
    }
    return trades;
}
//== tests
buy(List.of(new Offer(102, 1, 5), new Offer(101, 2, 3), new Offer(101, 3, 4)), 5, 101)
buy(List.of(new Offer(103, 1, 4), new Offer(101, 2, 3), new Offer(102, 3, 5)), 10, 103)
buy(List.of(new Offer(105, 1, 5), new Offer(104, 2, 2)), 6, 100)
