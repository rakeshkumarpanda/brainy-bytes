// 1.2 References, borrowing and slices
// Example "arrays" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

fn sum(nums: &[i32]) -> i32 {
    let mut total = 0;
    for n in nums {
        total += n;
    }
    total
}

fn main() {
    let a = [1, 2, 3, 4, 5];
    let middle = &a[1..4];             // type &[i32]
    println!("{middle:?} sums to {}", sum(middle));

    let v = vec![10, 20, 30];
    println!("whole vec sums to {}", sum(&v));   // &Vec<i32> works as &[i32]
    println!("a &[i32] is {} bytes", std::mem::size_of::<&[i32]>());
}
