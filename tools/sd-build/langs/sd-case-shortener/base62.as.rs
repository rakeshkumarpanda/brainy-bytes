//== starter
const LETTERS: &str = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

fn encode(n: u64) -> String {
    // your code here
    String::new()
}

fn decode(code: &str) -> Option<u64> {
    // your code here
    None
}

// The tests print a number as itself and None as null. You do not have to change this.
fn show(n: Option<u64>) -> String {
    n.map_or("null".to_string(), |n| n.to_string())
}
//== solution
const LETTERS: &str = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";

fn encode(mut n: u64) -> String {
    let mut signs = Vec::new();
    loop {
        signs.push(char::from(LETTERS.as_bytes()[(n % 62) as usize]));
        n /= 62;
        if n == 0 {
            return signs.iter().rev().collect();
        }
    }
}

fn decode(code: &str) -> Option<u64> {
    if code.is_empty() {
        return None;
    }
    let mut n = 0;
    for c in code.chars() {
        n = n * 62 + LETTERS.find(c)? as u64; // the question mark returns None for a strange sign
    }
    Some(n)
}

// The tests print a number as itself and None as null. You do not have to change this.
fn show(n: Option<u64>) -> String {
    n.map_or("null".to_string(), |n| n.to_string())
}
//== tests
encode(125)
encode(0)
show(decode("21"))
decode(&encode(6000000000)) == Some(6000000000)
show(decode("a-b"))
show(decode(""))
