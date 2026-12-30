//== starter
/// The tests print the result with this.
fn show(way: Option<(u32, u32)>) -> String {
    way.map_or("None".to_string(), |pair| format!("{pair:?}"))
}

fn way_back(backups: &[u32], gap: Option<u32>, mistake: u32) -> Option<(u32, u32)> {
    // your code here
    Some((0, 0))
}
//== solution
/// The tests print the result with this.
fn show(way: Option<(u32, u32)>) -> String {
    way.map_or("None".to_string(), |pair| format!("{pair:?}"))
}

fn way_back(backups: &[u32], gap: Option<u32>, mistake: u32) -> Option<(u32, u32)> {
    let target = mistake - 1;
    let base = *backups.iter().filter(|b| **b <= target).max()?;
    match gap {
        Some(gap) if (base..target).contains(&gap) => Some((base, gap)),
        _ => Some((base, target)),
    }
}
//== tests
show(way_back(&[0, 1440], None, 2000))
show(way_back(&[0, 1440], Some(1700), 2000))
show(way_back(&[0, 1440], Some(900), 2000))
show(way_back(&[0, 1440], None, 1440))
show(way_back(&[500], None, 300))
