// 2.5 Closures: functions that capture
// Example "traits" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn call_twice<F: Fn() -> i32>(f: F) -> i32 {
    f() + f()
}

fn call_mut_twice<F: FnMut()>(mut f: F) {
    f();
    f();
}

fn call_once<F: FnOnce() -> String>(f: F) -> String {
    f()
}

fn apply(f: fn(i32) -> i32, x: i32) -> i32 {        // a plain function pointer
    f(x)
}

fn double(x: i32) -> i32 { x * 2 }

fn make_adder(n: i32) -> impl Fn(i32) -> i32 {      // return a closure
    move |x| x + n
}

fn make_op(name: &str) -> Box<dyn Fn(i32) -> i32> { // different closures, one type
    match name {
        "square" => Box::new(|x| x * x),
        _ => Box::new(|x| -x),
    }
}

fn main() {
    let five = 5;
    println!("{}", call_twice(|| five));

    let mut count = 0;
    call_mut_twice(|| count += 1);
    println!("count = {count}");

    let name = String::from("Asha");
    println!("{}", call_once(move || name));         // gives name away

    println!("{} {}", apply(double, 21), apply(|x| x - 1, 10));
    let add5 = make_adder(5);
    println!("{} {} {}", add5(10), make_op("square")(7), make_op("neg")(7));
    let nums: Vec<String> = vec![1, 2, 3].iter().map(ToString::to_string).collect();
    println!("{nums:?}");
}
