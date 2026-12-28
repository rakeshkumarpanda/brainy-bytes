// 8.13 Object oriented design and patterns
// Program "wrap" in Rust, from the Brainy Bytes System Design subject.
// Compile it with rustc --edition 2024 wrap.rs and start the program it makes, or put it into src/main.rs of a Cargo project.

// Three wrappers with the same method as the service. Two orders of putting them on, and what the log sees.
use std::collections::HashMap;

#[derive(Debug)]
struct NoAnswer;

trait Menus {
    fn get(&mut self, day: &str) -> Result<String, NoAnswer>;
}

struct MenuService {
    failures: u32,
    calls: u32,
}
impl Menus for MenuService {
    fn get(&mut self, day: &str) -> Result<String, NoAnswer> {
        self.calls += 1;
        if self.failures > 0 {
            self.failures -= 1;
            return Err(NoAnswer);
        }
        Ok(format!("menu of {day}"))
    }
}

struct Log<M> {
    inner: M,
    lines: Vec<String>,
}
impl<M: Menus> Menus for Log<M> {
    fn get(&mut self, day: &str) -> Result<String, NoAnswer> {
        self.lines.push(day.to_string());
        self.inner.get(day)
    }
}

struct Cache<M> {
    inner: M,
    kept: HashMap<String, String>,
}
impl<M: Menus> Menus for Cache<M> {
    fn get(&mut self, day: &str) -> Result<String, NoAnswer> {
        if let Some(menu) = self.kept.get(day) {
            return Ok(menu.clone());
        }
        let menu = self.inner.get(day)?; // an error is never kept
        self.kept.insert(day.to_string(), menu.clone());
        Ok(menu)
    }
}

struct Retry<M> {
    inner: M,
    times: u32,
}
impl<M: Menus> Menus for Retry<M> {
    fn get(&mut self, day: &str) -> Result<String, NoAnswer> {
        for _ in 1..self.times {
            if let Ok(menu) = self.inner.get(day) {
                return Ok(menu);
            }
        }
        self.inner.get(day) // the last try, its error goes to the caller
    }
}

fn log<M>(inner: M) -> Log<M> {
    Log { inner, lines: vec![] }
}

fn cache<M>(inner: M) -> Cache<M> {
    Cache { inner, kept: HashMap::new() }
}

fn main() -> Result<(), NoAnswer> {
    let service = MenuService { failures: 2, calls: 0 };
    let mut menu = log(cache(Retry { inner: service, times: 3 }));
    println!("{} / {}", menu.get("Monday")?, menu.get("Monday")?);
    println!("log outside: {} lines, {} real calls", menu.lines.len(), menu.inner.inner.inner.calls);

    let service = MenuService { failures: 2, calls: 0 };
    let mut menu = cache(Retry { inner: log(service), times: 3 });
    println!("{} / {}", menu.get("Monday")?, menu.get("Monday")?);
    let log = &menu.inner.inner;
    println!("log inside:  {} lines, {} real calls", log.lines.len(), log.inner.calls);
    Ok(())
}
