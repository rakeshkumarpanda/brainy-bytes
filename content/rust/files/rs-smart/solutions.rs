// 3.1 Smart pointers: Box, Rc and RefCell
// Model answers for the assignments.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)
#![allow(unused, dead_code)]
// Every test prints ok when it passes.

// ===== Task 1: Length of a boxed list =====
enum List {
    Cons(i32, Box<List>),
    Nil,
}

fn len(list: &List) -> usize {
    match list {
        List::Cons(_, rest) => 1 + len(rest),
        List::Nil => 0,
    }
}

fn three() -> List {
    List::Cons(1, Box::new(List::Cons(2, Box::new(List::Cons(3, Box::new(List::Nil))))))
}

// ===== Task 2: A shared counter =====
use std::cell::RefCell;
use std::rc::Rc;

fn count_with(owners: usize, each: u32) -> (u32, usize) {
    let total = Rc::new(RefCell::new(0));
    let clones: Vec<Rc<RefCell<u32>>> = (0..owners).map(|_| Rc::clone(&total)).collect();
    for c in &clones {
        *c.borrow_mut() += each;
    }
    let value = *total.borrow();
    (value, Rc::strong_count(&total))
}

// ===== Task 3: Copy only when needed =====
use std::borrow::Cow;

fn no_tabs(s: &str) -> Cow<'_, str> {
    if s.contains('\t') {
        Cow::Owned(s.replace('\t', "    "))
    } else {
        Cow::Borrowed(s)
    }
}

fn borrowed(s: &str) -> bool {
    matches!(no_tabs(s), Cow::Borrowed(_))
}

fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    println!("Task 1: Length of a boxed list");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", len(&three())))); let w = String::from(r#"3"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", len(&List::Nil)))); let w = String::from(r#"0"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 2: A shared counter");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", count_with(3, 5)))); let w = String::from(r#"(15, 4)"#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", count_with(0, 9)))); let w = String::from(r#"(0, 1)"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
    }
    println!("Task 3: Copy only when needed");
    {
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", no_tabs("a\tb").to_string()))); let w = String::from(r#""a    b""#); match g { Ok(g) if g == w => println!("  test 1 ok"), Ok(g) => println!("  test 1 FAILED, got {} want {}", g, w), Err(_) => println!("  test 1 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", borrowed("plain")))); let w = String::from(r#"true"#); match g { Ok(g) if g == w => println!("  test 2 ok"), Ok(g) => println!("  test 2 FAILED, got {} want {}", g, w), Err(_) => println!("  test 2 FAILED, it panicked") } }
        { let g = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| format!("{:?}", borrowed("x\ty")))); let w = String::from(r#"false"#); match g { Ok(g) if g == w => println!("  test 3 ok"), Ok(g) => println!("  test 3 FAILED, got {} want {}", g, w), Err(_) => println!("  test 3 FAILED, it panicked") } }
    }
}
