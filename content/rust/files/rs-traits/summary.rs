// 2.3 Traits: shared behaviour
// Example "summary" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

pub trait Summary {
    fn summarize_author(&self) -> String;

    fn summarize(&self) -> String {                    // a default implementation
        format!("(Read more from {}...)", self.summarize_author())
    }
}

pub struct NewsArticle {
    pub headline: String,
    pub location: String,
}

impl Summary for NewsArticle {
    fn summarize_author(&self) -> String {
        String::from("the news desk")
    }
    fn summarize(&self) -> String {                    // override the default
        format!("{}, from {}", self.headline, self.location)
    }
}

pub struct SocialPost {
    pub username: String,
    pub content: String,
}

impl Summary for SocialPost {
    fn summarize_author(&self) -> String {
        format!("@{}", self.username)
    }
}

pub fn notify(item: &impl Summary) {
    println!("Breaking news! {}", item.summarize());
}

fn main() {
    let article = NewsArticle { headline: String::from("Rust 1.100 released"), location: String::from("Online") };
    let post = SocialPost { username: String::from("horse_ebooks"), content: String::from("of course") };
    notify(&article);
    notify(&post);
    println!("post says: {}", post.content);
}
