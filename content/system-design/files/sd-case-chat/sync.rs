// 8.3 Chat and presence
// Program "sync" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 sync.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// A phone comes back after three weeks. What does it load?
struct Chat {
    name: String,
    server: u32, // the last number on the server
    phone: u32,  // and on the phone
}

const PAGE: u32 = 30;

fn main() {
    let chats: Vec<Chat> = (1..=40)
        .map(|n| {
            let last = 120 + 35 * n;
            let missed = match n {
                1..=20 => 0,
                21..=30 => 3,
                _ => 400,
            };
            Chat { name: format!("chat{n}"), server: last, phone: last - missed }
        })
        .collect();

    let missed: Vec<u32> = chats.iter().map(|c| c.server - c.phone).filter(|&missed| missed > 0).collect();
    let everything: u32 = missed.iter().sum();
    let first: u32 = missed.iter().map(|&n| n.min(PAGE)).sum();
    println!("{} chats, {} of them have news", chats.len(), missed.len());
    println!("everything that was missed: {},{:03} messages", everything / 1000, everything % 1000);
    println!("last page of each changed chat: {first} messages");
    let Chat { name, server, phone } = &chats[39];
    println!("{name}: phone has up to {phone}, server has up to {server}");
    println!("  load {} to {server} now, and remember the hole {} to {}", server - PAGE + 1, phone + 1, server - PAGE);
}
