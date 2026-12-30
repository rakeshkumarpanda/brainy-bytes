//== starter
fn ttfb(stack: &str, rtt: u32, server_ms: u32) -> u32 {
    // your code here
    0
}
//== solution
fn ttfb(stack: &str, rtt: u32, server_ms: u32) -> u32 {
    let handshake = match stack {
        "tls12" => 3,
        "tls13" => 2,
        "quic" => 1,
        _ => 0,
    };
    (handshake + 1) * rtt + server_ms
}
//== tests
ttfb("tls12", 100, 20)
ttfb("tls13", 80, 20)
ttfb("quic", 50, 0)
ttfb("0rtt", 80, 20)
