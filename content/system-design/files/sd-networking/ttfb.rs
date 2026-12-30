// 1.2 Networking that changes designs
// Program "ttfb" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 ttfb.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Round trips before the first byte, for four protocol stacks.
// Change rtt to your own: 10 ms in one city, 80 ms across a continent, 200 ms across the world.
fn main() {
    let rtt = 100; // ms
    let server_ms = 20; // time the server spends on the request

    let handshake_trips = [
        ("HTTP/2, TCP + TLS 1.2", 3), // TCP 1, TLS 1.2 2
        ("HTTP/2, TCP + TLS 1.3", 2), // TCP 1, TLS 1.3 1
        ("HTTP/3, QUIC new", 1),      // transport and TLS 1.3 together
        ("HTTP/3, QUIC 0-RTT", 0),    // the request rides in the first flight
    ];
    for (stack, handshake) in handshake_trips {
        let trips = handshake + 1; // plus the request and its reply
        println!("{stack:24} {trips} round trips -> first byte after {} ms", trips * rtt + server_ms);
    }
}
