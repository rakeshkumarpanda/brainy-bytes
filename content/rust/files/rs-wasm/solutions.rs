// 4.5 WebAssembly: Rust in the browser
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Count live neighbours =====
fn neighbours(cells: &[bool], w: usize, h: usize, r: usize, c: usize) -> u8 {
    let mut n = 0;
    for dr in [h - 1, 0, 1] {
        for dc in [w - 1, 0, 1] {
            if dr == 0 && dc == 0 {
                continue;
            }
            n += cells[((r + dr) % h) * w + (c + dc) % w] as u8;
        }
    }
    n
}

fn grid(rows: &[&str]) -> Vec<bool> {
    rows.iter().flat_map(|r| r.chars().map(|ch| ch == '#')).collect()
}

// ===== Task 2: One Game of Life step =====
fn step(rows: &[&str]) -> Vec<String> {
    let h = rows.len();
    let w = rows[0].len();
    let g: Vec<Vec<bool>> = rows.iter().map(|r| r.chars().map(|c| c == '#').collect()).collect();
    (0..h)
        .map(|r| {
            (0..w)
                .map(|c| {
                    let mut n = 0;
                    for dr in [h - 1, 0, 1] {
                        for dc in [w - 1, 0, 1] {
                            if (dr, dc) != (0, 0) && g[(r + dr) % h][(c + dc) % w] {
                                n += 1;
                            }
                        }
                    }
                    if matches!((g[r][c], n), (true, 2) | (true, 3) | (false, 3)) { '#' } else { '.' }
                })
                .collect()
        })
        .collect()
}

// ===== Task 3: Work inside a byte buffer =====
fn upper_in(mem: &mut [u8], ptr: usize, len: usize) -> Option<usize> {
    let part = mem.get_mut(ptr..ptr.checked_add(len)?)?;
    let mut changed = 0;
    for b in part {
        if b.is_ascii_lowercase() {
            *b = b.to_ascii_uppercase();
            changed += 1;
        }
    }
    Some(changed)
}

fn demo(text: &str, ptr: usize, len: usize) -> (Option<usize>, String) {
    let mut mem = text.as_bytes().to_vec();
    let r = upper_in(&mut mem, ptr, len);
    (r, String::from_utf8(mem).unwrap())
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Count live neighbours");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", neighbours(&grid(&["...", "###", "..."]), 3, 3, 0, 1)))); let w = String::from(r#"3"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", neighbours(&grid(&["#..", "...", "..."]), 3, 3, 2, 2)))); let w = String::from(r#"1"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", neighbours(&grid(&["....", ".#..", "....", "...."]), 4, 4, 1, 1)))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
    println!("Task 2: One Game of Life step");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", step(&[".....", "..#..", "..#..", "..#..", "....."])))); let w = String::from(r#"[".....", ".....", ".###.", ".....", "....."]"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", step(&["....", ".##.", ".##.", "...."])))); let w = String::from(r#"["....", ".##.", ".##.", "...."]"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 3: Work inside a byte buffer");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", demo("hello wasm", 0, 5)))); let w = String::from(r#"(Some(5), "HELLO wasm")"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", demo("hi 2 you", 3, 5)))); let w = String::from(r#"(Some(3), "hi 2 YOU")"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", demo("abc", 2, 5)))); let w = String::from(r#"(None, "abc")"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
