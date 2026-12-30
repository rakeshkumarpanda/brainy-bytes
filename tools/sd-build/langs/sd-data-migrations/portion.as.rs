//== starter
struct Row {
    id: u32,
    name: &'static str,
    full: Option<&'static str>,
}

/// The tests use this short way to write a row.
fn row(id: u32, name: &'static str, full: Option<&'static str>) -> Row {
    Row { id, name, full }
}

/// The tests print the two results with this.
fn show((filled, last): (usize, Option<u32>)) -> (usize, String) {
    (filled, last.map_or("None".to_string(), |id| id.to_string()))
}

fn portion(rows: &mut [Row], last: u32, size: usize) -> (usize, Option<u32>) {
    // your code here
    (99, None)
}
//== solution
struct Row {
    id: u32,
    name: &'static str,
    full: Option<&'static str>,
}

/// The tests use this short way to write a row.
fn row(id: u32, name: &'static str, full: Option<&'static str>) -> Row {
    Row { id, name, full }
}

/// The tests print the two results with this.
fn show((filled, last): (usize, Option<u32>)) -> (usize, String) {
    (filled, last.map_or("None".to_string(), |id| id.to_string()))
}

fn portion(rows: &mut [Row], last: u32, size: usize) -> (usize, Option<u32>) {
    let (mut filled, mut bookmark) = (0, None);
    for row in rows.iter_mut().filter(|row| row.id > last).take(size) {
        if row.full.is_none() {
            row.full = Some(row.name);
            filled += 1;
        }
        bookmark = Some(row.id);
    }
    (filled, bookmark)
}
//== tests
show(portion(&mut [row(1, "a", None), row(4, "b", None), row(9, "c", None)], 0, 2))
show(portion(&mut [row(1, "a", Some("A new")), row(4, "b", None)], 0, 2))
show(portion(&mut [row(1, "a", Some("x")), row(4, "b", Some("y")), row(9, "c", None)], 0, 2))
show(portion(&mut [row(1, "a", None)], 1, 2))
(|mut t: [Row; 1]| (show(portion(&mut t, 0, 5)), t[0].full.unwrap_or("None")))([row(3, "old", Some("Asha"))])
