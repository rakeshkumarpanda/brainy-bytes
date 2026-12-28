// 8.2 News feed and notifications
// Program "rank" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 rank.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// From candidates to a page: a score for each post, and never two posts of one author in a row.
#[derive(Clone)]
struct Post {
    author: &'static str,
    hours: i32,
    closeness: f64, // from 0 to 1
    likes: u32,
}

impl Post {
    fn score(&self) -> f64 {
        let digits = self.likes.to_string().len();
        let interest = self.closeness + 0.1 * digits as f64; // digits: 10 times the likes count only a little more
        interest / f64::from(self.hours + 2).powf(0.8) // an old post sinks
    }
}

/// Writes 9000 as 9,000.
fn thousands(n: u32) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn authors(posts: &[Post]) -> String {
    posts.iter().map(|p| p.author).collect::<Vec<_>>().join(" ")
}

fn main() {
    let post = |author, hours, closeness, likes| Post { author, hours, closeness, likes };
    let mut ranked = vec![
        post("asha", 1, 0.9, 12),
        post("asha", 2, 0.9, 40),
        post("asha", 3, 0.9, 5),
        post("star", 1, 0.2, 9000),
        post("star", 6, 0.2, 20000),
        post("carl", 20, 0.8, 3),
        post("dev", 4, 0.5, 30),
    ];
    ranked.sort_by(|a, b| b.score().total_cmp(&a.score()));
    for p in &ranked {
        println!("{:.3}  {:4} {:2} h old, {} likes", p.score(), p.author, p.hours, thousands(p.likes));
    }

    let mut page: Vec<Post> = Vec::new();
    let mut rest = ranked.clone();
    while !rest.is_empty() {
        let last = page.last().map(|p| p.author);
        let at = rest.iter().position(|p| Some(p.author) != last).unwrap_or(0); // if only one author is left, take the best one
        page.push(rest.remove(at));
    }
    println!("by score:     {}", authors(&ranked));
    println!("on the page:  {}", authors(&page));
}
