//== starter
fn encode(numbers: &[u64]) -> Vec<u8> {
    // your code here
    vec![]
}

fn decode(data: &[u8]) -> Result<Vec<u64>, String> {
    // your code here. Return an Err if the data ends inside a number
    Ok(vec![])
}

/// Writes the bytes as text for the tests.
fn hex(data: &[u8]) -> String {
    data.iter().map(|byte| format!("{byte:02x}")).collect()
}

/// Writes the numbers as text for the tests, or the word broken.
fn safe(data: &[u8]) -> String {
    decode(data).map_or("broken".to_string(), |numbers| format!("{numbers:?}"))
}
//== solution
fn encode(numbers: &[u64]) -> Vec<u8> {
    let mut out = vec![];
    for &number in numbers {
        let mut n = number;
        while n > 127 {
            out.push((n & 127 | 128) as u8);
            n >>= 7;
        }
        out.push(n as u8);
    }
    out
}

fn decode(data: &[u8]) -> Result<Vec<u64>, String> {
    let (mut numbers, mut n, mut shift) = (vec![], 0, 0);
    for &byte in data {
        n |= u64::from(byte & 127) << shift;
        if byte > 127 {
            shift += 7;
        } else {
            numbers.push(n);
            (n, shift) = (0, 0);
        }
    }
    if shift > 0 {
        return Err("the data ends inside a number".to_string());
    }
    Ok(numbers)
}

/// Writes the bytes as text for the tests.
fn hex(data: &[u8]) -> String {
    data.iter().map(|byte| format!("{byte:02x}")).collect()
}

/// Writes the numbers as text for the tests, or the word broken.
fn safe(data: &[u8]) -> String {
    decode(data).map_or("broken".to_string(), |numbers| format!("{numbers:?}"))
}
//== tests
hex(&encode(&[150]))
hex(&encode(&[0, 127, 128]))
safe(&encode(&[5, 300, 2_000_000, 0]))
safe(&[0x96])
safe(&[])
