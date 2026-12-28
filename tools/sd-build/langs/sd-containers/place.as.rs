//== starter
fn place(nodes: &[u32], pods: &[u32]) -> Vec<Option<usize>> {
    // your code here
    vec![]
}

/// show writes a list of places as the tests expect it.
fn show(places: Vec<Option<usize>>) -> Vec<String> {
    places.iter().map(|p| p.map_or("None".to_string(), |i| i.to_string())).collect()
}
//== solution
fn place(nodes: &[u32], pods: &[u32]) -> Vec<Option<usize>> {
    let mut free = nodes.to_vec();
    let mut result = Vec::new();
    for &need in pods {
        // max_by_key gives the last of equal machines, so we go backwards to get the first
        let best = (0..free.len()).rev().max_by_key(|&i| free[i]).filter(|&i| free[i] >= need);
        if let Some(i) = best {
            free[i] -= need;
        }
        result.push(best);
    }
    result
}

/// show writes a list of places as the tests expect it.
fn show(places: Vec<Option<usize>>) -> Vec<String> {
    places.iter().map(|p| p.map_or("None".to_string(), |i| i.to_string())).collect()
}
//== tests
show(place(&[4000, 4000], &[1000, 1000, 3000, 3000]))
show(place(&[4000, 4000, 4000], &[1000, 1500, 1000, 1000, 1500, 1000, 3000]))
show(place(&[], &[100]))
show(place(&[500], &[500, 1]))
