//== starter
/// The check number CRC-32, then the remainder by 1000.
fn place(text: &str) -> u32 {
    let mut crc = !0u32;
    for byte in text.bytes() {
        crc ^= u32::from(byte);
        for _ in 0..8 {
            crc = if crc & 1 == 1 { (crc >> 1) ^ 0xedb8_8320 } else { crc >> 1 };
        }
    }
    !crc % 1000
}

/// The tests use this to print the machines in order.
fn sorted(mut names: Vec<&'static str>) -> Vec<&'static str> {
    names.sort();
    names
}

fn build(weights: &[(&'static str, u32)]) -> Vec<(u32, &'static str)> {
    // your code here
    vec![]
}

fn owners(ring: &[(u32, &'static str)], key: &str, copies: usize) -> Vec<&'static str> {
    // your code here
    vec![]
}
//== solution
/// The check number CRC-32, then the remainder by 1000.
fn place(text: &str) -> u32 {
    let mut crc = !0u32;
    for byte in text.bytes() {
        crc ^= u32::from(byte);
        for _ in 0..8 {
            crc = if crc & 1 == 1 { (crc >> 1) ^ 0xedb8_8320 } else { crc >> 1 };
        }
    }
    !crc % 1000
}

/// The tests use this to print the machines in order.
fn sorted(mut names: Vec<&'static str>) -> Vec<&'static str> {
    names.sort();
    names
}

fn build(weights: &[(&'static str, u32)]) -> Vec<(u32, &'static str)> {
    let points = |&(machine, n): &(&'static str, u32)| (0..n).map(move |i| (place(&format!("{machine}-{i}")), machine));
    let mut ring: Vec<_> = weights.iter().flat_map(points).collect();
    ring.sort();
    ring
}

fn owners(ring: &[(u32, &'static str)], key: &str, copies: usize) -> Vec<&'static str> {
    let start = ring.partition_point(|(p, _)| *p < place(key));
    let mut found = vec![];
    for (_, machine) in ring[start..].iter().chain(&ring[..start]) {
        if found.len() < copies && !found.contains(machine) {
            found.push(*machine);
        }
    }
    found
}
//== tests
build(&[("a", 3), ("b", 5)]).len()
build(&[("a", 2), ("b", 1)]).is_sorted()
owners(&[(100, "a"), (400, "b"), (900, "c")], "x", 1) == [if place("x") <= 100 || place("x") > 900 { "a" } else if place("x") <= 400 { "b" } else { "c" }]
sorted(owners(&build(&[("a", 4), ("b", 4), ("c", 4)]), "user", 3))
sorted(owners(&build(&[("a", 4), ("b", 4)]), "user", 3))
owners(&[(place("k"), "here"), (999, "last")], "k", 1)
