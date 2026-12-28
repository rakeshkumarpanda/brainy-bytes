//== starter
/// Every letter of a and b is the check number of one box.
fn compare(a: &str, b: &str) -> (Vec<usize>, usize) {
    // your code here
    (vec![], 0)
}
//== solution
fn tree(boxes: &str) -> Vec<Vec<String>> {
    let mut levels = vec![boxes.chars().map(String::from).collect::<Vec<_>>()];
    while levels[0].len() > 1 {
        let above = levels[0].chunks(2).map(|pair| format!("({}{})", pair[0], pair[1])).collect();
        levels.insert(0, above);
    }
    levels
}

/// Every letter of a and b is the check number of one box.
fn compare(a: &str, b: &str) -> (Vec<usize>, usize) {
    let (mut look, mut bad, mut compared) = (vec![0], vec![], 0);
    for (left, right) in tree(a).iter().zip(tree(b)) {
        compared += look.len();
        bad = look.iter().copied().filter(|i| left[*i] != right[*i]).collect();
        look = bad.iter().flat_map(|i| [2 * i, 2 * i + 1]).collect();
    }
    (bad, compared)
}
//== tests
compare("abcdefgh", "abcdXfgh")
compare("abcdefgh", "abcdefgh")
compare("abcd", "Xbcd")
compare("abcd", "XbcY")
compare("a", "b")
