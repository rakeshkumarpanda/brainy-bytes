//== starter
type Range = (u32, u32); // start and length

fn rewrite(start: u32, length: u32, q: u32, n: u32) -> Vec<Range> {
    // your code here
    vec![]
}
//== solution
type Range = (u32, u32); // start and length

fn rewrite(start: u32, length: u32, q: u32, n: u32) -> Vec<Range> {
    if q <= start {
        return vec![(start + n, length)];
    }
    if q >= start + length {
        return vec![(start, length)];
    }
    let left = q - start;
    vec![(start, left), (start + n, length - left)]
}
//== tests
rewrite(5, 3, 2, 4)
rewrite(5, 3, 8, 4)
rewrite(5, 3, 5, 1)
rewrite(5, 3, 6, 2)
rewrite(0, 10, 9, 1)
