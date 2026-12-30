// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "salt" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add hex sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// Three users, two of them with the same password. What does somebody see who gets hold of the table?
use sha2::{Digest, Sha256};
use std::collections::HashSet;

struct User {
    name: &'static str,
    password: &'static str,
    salt: &'static str,
}

const fn user(name: &'static str, password: &'static str, salt: &'static str) -> User {
    User { name, password, salt }
}

// salts are random in real life, and much longer
const PEOPLE: [User; 3] = [user("asha", "tea-and-rain-7", "9f31"), user("ben", "sunshine", "c07a"), user("carl", "sunshine", "51de")];

fn digest(text: &str) -> String {
    let mut hash = hex::encode(Sha256::digest(text));
    hash.truncate(12); // shortened, so that it fits on the page
    hash
}

fn names(open: impl Fn(&User) -> bool) -> Vec<&'static str> {
    PEOPLE.iter().filter(|user| open(user)).map(|user| user.name).collect()
}

fn main() {
    println!("without a salt");
    for user in &PEOPLE {
        println!("  {:5} {}", user.name, digest(user.password));
    }
    let ready: HashSet<String> = ["123456", "password", "sunshine"].map(digest).into(); // computed once, years ago
    println!("  one ready list opens: {:?}", names(|user| ready.contains(&digest(user.password))));

    println!("with a salt");
    let salted = |user: &User| digest(&format!("{}{}", user.salt, user.password));
    for user in &PEOPLE {
        println!("  {:5} {} {}", user.name, user.salt, salted(user));
    }
    println!("  the ready list opens: {:?}", names(|user| ready.contains(&salted(user))));
    println!("one letter changed: {} and {}", digest("sunshine"), digest("sunshinf"));
}
