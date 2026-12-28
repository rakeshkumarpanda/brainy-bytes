// 1.2 Networking that changes designs
// Program "hol" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 hol.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// One lost packet. Packets of three files are mixed on the wire: h1 c1 j1 h2 c2 j2 ...
// Packet h1 is lost, and its second copy arrives some moments later. When can each file be read?
struct Packet {
    name: &'static str,
    arrive: u32,
}

fn latest<'a>(packets: impl Iterator<Item = &'a Packet>) -> u32 {
    packets.map(|p| p.arrive).max().unwrap_or(0)
}

fn ready_tcp(wire: &[Packet], file: char) -> u32 {
    // TCP hands bytes over strictly in order, so a packet waits for every earlier packet
    let last = wire.iter().rposition(|p| p.name.starts_with(file)).unwrap_or(0);
    latest(wire[..=last].iter())
}

fn ready_quic(wire: &[Packet], file: char) -> u32 {
    // QUIC keeps each stream in order on its own
    latest(wire.iter().filter(|p| p.name.starts_with(file)))
}

fn main() {
    let delay = 10;
    let names = ["h1", "c1", "j1", "h2", "c2", "j2", "h3", "c3", "j3"];
    let mut wire: Vec<Packet> = (1..).zip(names).map(|(arrive, name)| Packet { name, arrive }).collect();
    wire[0].arrive += delay; // h1 is lost, sent again

    for (file, name) in [('h', "HTML"), ('c', "CSS"), ('j', "JS")] {
        let (tcp, quic) = (ready_tcp(&wire, file), ready_quic(&wire, file));
        println!("{name:4} HTTP/2 over TCP ready at {tcp},  HTTP/3 over QUIC ready at {quic}");
    }
}
