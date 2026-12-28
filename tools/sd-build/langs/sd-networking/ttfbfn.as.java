//== starter
static int ttfb(String stack, int rtt, int serverMs) {
    // your code here
    return 0;
}
//== solution
static int ttfb(String stack, int rtt, int serverMs) {
    int handshake = switch (stack) {
        case "tls12" -> 3;
        case "tls13" -> 2;
        case "quic" -> 1;
        default -> 0;
    };
    return (handshake + 1) * rtt + serverMs;
}
//== tests
ttfb("tls12", 100, 20)
ttfb("tls13", 80, 20)
ttfb("quic", 50, 0)
ttfb("0rtt", 80, 20)
