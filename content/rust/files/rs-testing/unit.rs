// 2.7 Testing with cargo test
// Example "unit" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

pub fn add_two(a: u64) -> u64 {
    a + 2
}

#[derive(Debug)]
pub struct Guess {
    value: i32,
}

impl Guess {
    pub fn new(value: i32) -> Guess {
        if value < 1 || value > 100 {
            panic!("Guess value must be between 1 and 100, got {value}.");
        }
        Guess { value }
    }
}

fn internal_double(x: i32) -> i32 {
    x * 2
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn it_adds_two() {
        assert_eq!(add_two(2), 4);
    }

    #[test]
    fn private_functions_can_be_tested() {
        assert_eq!(internal_double(21), 42);
    }

    #[test]
    #[should_panic(expected = "between 1 and 100")]
    fn greater_than_100() {
        Guess::new(200);
    }

    #[test]
    fn returns_result() -> Result<(), String> {
        if add_two(2) == 4 { Ok(()) } else { Err(String::from("two plus two does not equal four")) }
    }

    #[test]
    #[ignore]
    fn expensive_test() {
        assert_eq!(Guess::new(50).value, 50);
    }
}
