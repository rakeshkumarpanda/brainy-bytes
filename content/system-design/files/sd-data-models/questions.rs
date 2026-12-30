// 3.2 Choosing a data model
// Program "questions" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 questions.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// The questions of one product with their rates. Which ones does each model answer with a single lookup?
fn main() {
    let questions: [(&str, u32, &[&str]); 5] = [
        // name, per second, can be answered by
        ("open one profile by its id", 4_000, &["document", "key value", "tables"]),
        ("log in: find a person by email", 300, &["tables"]),
        ("change the name of a company", 1, &["tables"]),
        ("all people of one company", 50, &["tables"]),
        ("friends of the friends of a person", 20, &["graph"]),
    ];
    let total: u32 = questions.iter().map(|(_, rate, _)| rate).sum();
    for model in ["key value", "document", "tables", "graph"] {
        let good: Vec<u32> = questions.iter().filter(|(_, _, models)| models.contains(&model)).map(|(_, rate, _)| *rate).collect();
        let share = 100.0 * f64::from(good.iter().sum::<u32>()) / f64::from(total);
        println!("{model:10} answers {} of {} questions directly, {share:.1}% of the traffic", good.len(), questions.len());
    }
}
