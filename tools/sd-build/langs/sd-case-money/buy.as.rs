//== starter
/// Each offer is (price, number, shares), and each trade is (number, shares, price).
fn buy(sells: &[(u32, u32, u32)], mut shares: u32, limit: u32) -> Vec<(u32, u32, u32)> {
    // your code here
    vec![]
}
//== solution
/// Each offer is (price, number, shares), and each trade is (number, shares, price).
fn buy(sells: &[(u32, u32, u32)], mut shares: u32, limit: u32) -> Vec<(u32, u32, u32)> {
    let mut sorted = sells.to_vec();
    sorted.sort();
    let mut trades = Vec::new();
    for (price, number, offered) in sorted {
        if price > limit || shares == 0 {
            break;
        }
        let n = shares.min(offered);
        trades.push((number, n, price));
        shares -= n;
    }
    trades
}
//== tests
buy(&[(102, 1, 5), (101, 2, 3), (101, 3, 4)], 5, 101)
buy(&[(103, 1, 4), (101, 2, 3), (102, 3, 5)], 10, 103)
buy(&[(105, 1, 5), (104, 2, 2)], 6, 100)
