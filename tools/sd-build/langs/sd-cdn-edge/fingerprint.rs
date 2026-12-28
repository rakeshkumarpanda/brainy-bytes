//@note The hash comes from the crate sha2, and the crate hex writes it as text. The standard library of Rust has neither of them.
// A file name that contains a hash of the content. New content, new name.
use sha2::{Digest, Sha256};

fn publish(name: &str, content: &str) -> String {
    let digest = hex::encode(Sha256::digest(content));
    let (stem, ending) = name.rsplit_once('.').unwrap_or((name, ""));
    format!("{stem}.{}.{ending}", &digest[..8])
}

fn main() {
    let monday = publish("app.js", "show('hello')");
    let tuesday = publish("app.js", "show('hello again')");
    let wednesday = publish("app.js", "show('hello again')"); // released again without a change

    for (day, name) in [("Monday", &monday), ("Tuesday", &tuesday), ("Wednesday", &wednesday)] {
        println!("{day:10} index.html says <script src=\"/{name}\">");
    }
    println!("Tuesday needs a new download: {}", tuesday != monday);
    println!("Wednesday needs a new download: {}", wednesday != tuesday);
}
