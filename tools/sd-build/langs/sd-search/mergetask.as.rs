//== starter
type Hit = (i32, u32); // score and page

fn next_page(shards: &[Vec<Hit>], size: usize, after: Option<Hit>) -> Vec<Hit> {
    // your code here
    vec![(0, 0)]
}
//== solution
type Hit = (i32, u32); // score and page

fn place(hit: &Hit) -> (i32, u32) {
    (-hit.0, hit.1)
}

fn next_page(shards: &[Vec<Hit>], size: usize, after: Option<Hit>) -> Vec<Hit> {
    let mut sent: Vec<Hit> = Vec::new();
    for hits in shards {
        let later = hits.iter().filter(|hit| after.is_none_or(|seen| place(hit) > place(&seen)));
        sent.extend(later.take(size));
    }
    sent.sort_by_key(place);
    sent.truncate(size);
    sent
}
//== tests
next_page(&[vec![(9, 1), (5, 4)], vec![(8, 2), (7, 3)]], 2, None)
next_page(&[vec![(9, 1), (5, 4)], vec![(8, 2), (7, 3)]], 2, Some((8, 2)))
next_page(&[vec![(5, 1), (5, 3)], vec![(5, 2), (4, 9)]], 2, Some((5, 1)))
next_page(&[vec![], vec![(1, 7)]], 5, None)
next_page(&[vec![(3, 1)]], 2, Some((3, 1)))
