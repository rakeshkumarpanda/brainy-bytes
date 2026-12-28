//== starter
fn owner(ring: &[(u32, &'static str)], position: u32) -> Option<&'static str> {
    // your code here. Return Some(server), or None when the ring is empty
    Some("?")
}
//== solution
fn owner(ring: &[(u32, &'static str)], position: u32) -> Option<&'static str> {
    let mut ring = ring.to_vec();
    ring.sort();
    let i = ring.partition_point(|&(at, _)| at < position); // how many points lie before the position
    let (_, server) = ring.get(i).or(ring.first())?; // none is left: over the top of the ring
    Some(server)
}
//== tests
owner(&[(50, "A"), (150, "B"), (300, "C")], 60).unwrap_or("None")
owner(&[(300, "C"), (50, "A"), (150, "B")], 150).unwrap_or("None")
owner(&[(50, "A"), (150, "B"), (300, "C")], 310).unwrap_or("None")
owner(&[], 5).unwrap_or("None")
