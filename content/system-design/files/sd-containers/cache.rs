// 7.6 Containers and Kubernetes from zero
// Program "cache" in Rust, from the Brainy Bytes System Design subject.
// Make a project with cargo new demo and run cargo add sha2 in it.
// Save the file as src/main.rs and run it with cargo run.

// The name of a layer is a fingerprint of the instruction, of the files it uses and of everything below it.
use sha2::{Digest, Sha256};
use std::collections::{HashMap, HashSet};

type Step = (&'static str, &'static [&'static str]);

fn build(steps: &[Step], files: &HashMap<&str, &str>, cache: &mut HashSet<String>) -> Vec<(&'static str, String, &'static str)> {
    let mut below = String::new();
    let mut report = Vec::new();
    for (text, uses) in steps {
        let content: String = uses.iter().map(|f| files[f]).collect();
        let hash = Sha256::digest(format!("{below}{text}{content}"));
        let name: String = hash[..4].iter().map(|byte| format!("{byte:02x}")).collect();
        let is_new = cache.insert(name.clone()); // insert says whether the name was missing
        report.push((*text, name.clone(), if is_new { "built" } else { "cache" }));
        below = name;
    }
    report
}

fn main() {
    let mut files = HashMap::from([("requirements.txt", "flask"), ("shop.py", "print('tea')")]);
    let steps: [Step; 4] = [
        ("FROM python:3.13-slim", &[]),
        ("COPY requirements.txt .", &["requirements.txt"]),
        ("RUN pip install -r requirements.txt", &[]),
        ("COPY . .", &["requirements.txt", "shop.py"]),
    ];
    let mut cache = HashSet::new();
    for change in ["first build", "new line in shop.py", "new library"] {
        match change {
            "new line in shop.py" => files.insert("shop.py", "print('coffee')"),
            "new library" => files.insert("requirements.txt", "flask redis"),
            _ => None,
        };
        println!("{change}");
        for (text, name, how) in build(&steps, &files, &mut cache) {
            println!("  {name}  {how}  {text}");
        }
    }
}
