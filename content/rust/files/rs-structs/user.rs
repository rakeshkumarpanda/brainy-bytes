// 1.3 Structs and methods
// Example "user" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

struct User {
    active: bool,
    username: String,
    email: String,
    sign_in_count: u64,
}

fn build_user(email: String, username: String) -> User {
    User {
        active: true,
        username,                      // field init shorthand
        email,
        sign_in_count: 1,
    }
}

fn main() {
    let mut user1 = build_user(String::from("asha@example.com"), String::from("asha"));
    user1.email = String::from("asha@rust.dev");    // the whole value must be mut
    println!("{} <{}> signed in {} time(s)", user1.username, user1.email, user1.sign_in_count);

    let user2 = User {
        email: String::from("ravi@example.com"),
        ..user1                        // take the remaining fields from user1
    };
    println!("{} is active: {}", user2.username, user2.active);
    println!("user1 still has its email: {}", user1.email);
    // println!("{}", user1.username);  // error: username was moved into user2
}
