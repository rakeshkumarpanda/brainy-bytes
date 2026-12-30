//@note The settings are fields of a struct, so the rest of the program cannot misspell their names. The type of a field decides how its text is read. The loader gets a map here, and in a real program it asks std::env::var.
// Read the settings once, at the start, and refuse to start when they are wrong.
use std::collections::HashMap;
use std::fmt;

struct Settings {
    database_url: String,
    pool_size: u32,
    payment_timeout_ms: u32,
}

impl fmt::Display for Settings {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let hidden = if self.database_url.is_empty() { "" } else { "***" }; // it contains the password
        write!(f, "{{DATABASE_URL: {hidden}, POOL_SIZE: {}, PAYMENT_TIMEOUT_MS: {}}}", self.pool_size, self.payment_timeout_ms)
    }
}

struct Loader<'a> {
    env: &'a HashMap<&'a str, &'a str>,
    problems: Vec<String>,
}

impl Loader<'_> {
    fn text(&mut self, name: &str) -> String {
        if !self.env.contains_key(name) {
            self.problems.push(format!("{name} is missing"));
        }
        self.env.get(name).copied().unwrap_or_default().into()
    }

    fn number(&mut self, name: &str, default: u32, ok: impl Fn(u32) -> bool) -> u32 {
        let Some(raw) = self.env.get(name) else { return default };
        let value = raw.parse().ok();
        match value {
            None => self.problems.push(format!("{name} should be int, got '{raw}'")),
            Some(value) if !ok(value) => self.problems.push(format!("{name} has the impossible value {value}")),
            Some(_) => {}
        }
        value.unwrap_or(default)
    }
}

fn load(env: &HashMap<&str, &str>) -> Result<Settings, Vec<String>> {
    let mut l = Loader { env, problems: vec![] };
    let settings = Settings {
        database_url: l.text("DATABASE_URL"),
        pool_size: l.number("POOL_SIZE", 10, |v| (1..=100).contains(&v)),
        payment_timeout_ms: l.number("PAYMENT_TIMEOUT_MS", 800, |v| v > 0),
    };
    if l.problems.is_empty() { Ok(settings) } else { Err(l.problems) }
}

fn main() {
    for env in [
        HashMap::from([("DATABASE_URL", "postgres://app:secret@db/shop"), ("POOL_SIZE", "20")]),
        HashMap::from([("POOL_SIZE", "2O"), ("PAYMENT_TIMEOUT_MS", "0")]),
    ] {
        match load(&env) {
            Ok(settings) => println!("start with {settings}"),
            Err(problems) => {
                println!("refuse to start:");
                for problem in problems {
                    println!("  - {problem}");
                }
            }
        }
    }
}
