// 3.5 Unsafe Rust and FFI
// Example "raw" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn main() {
    let mut num = 5;
    let r1 = &raw const num;   // making raw pointers is safe
    let r2 = &raw mut num;
    println!("r1 points to address {}", if r1.is_null() { "null" } else { "a real place" });
    unsafe {
        println!("r1 reads {}", *r1);   // reading through one needs unsafe
        *r2 = 10;
        println!("after writing through r2, num is {}", *r1);
    }
    let v = [10, 20, 30];
    let p = v.as_ptr();
    let third = unsafe { *p.add(2) };    // pointer maths: we promise 2 is in bounds
    println!("third item through a raw pointer: {third}");
}
