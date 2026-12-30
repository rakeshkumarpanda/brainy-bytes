//== starter
use std::fmt;

type Row = (u32, u32); // the second and the id

/// The rows of this page and the cursor for the next one. The tests print it as a pair.
struct Page {
    rows: Vec<Row>,
    next: Option<Row>,
}

impl fmt::Debug for Page {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let next = self.next.map_or("None".to_string(), |row| format!("{row:?}"));
        write!(f, "({:?}, {next})", self.rows)
    }
}

fn page(rows: &[Row], size: usize, cursor: Option<Row>) -> Page {
    // your code here
    Page { rows: vec![], next: Some((0, 0)) }
}
//== solution
use std::{cmp::Reverse, fmt};

type Row = (u32, u32); // the second and the id

/// The rows of this page and the cursor for the next one. The tests print it as a pair.
struct Page {
    rows: Vec<Row>,
    next: Option<Row>,
}

impl fmt::Debug for Page {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let next = self.next.map_or("None".to_string(), |row| format!("{row:?}"));
        write!(f, "({:?}, {next})", self.rows)
    }
}

fn page(rows: &[Row], size: usize, cursor: Option<Row>) -> Page {
    // tuples are compared from left to right
    let mut behind: Vec<Row> = rows.iter().copied().filter(|row| cursor.is_none_or(|last| *row < last)).collect();
    behind.sort_by_key(|row| Reverse(*row));
    let more = behind.len() > size;
    behind.truncate(size);
    let next = if more { behind.last().copied() } else { None };
    Page { rows: behind, next }
}
//== tests
page(&[(5, 7), (5, 6), (5, 5), (4, 4)], 2, None)
page(&[(5, 7), (5, 6), (5, 5), (4, 4)], 2, Some((5, 6)))
page(&[(4, 4), (5, 5), (9, 8), (5, 6), (5, 7)], 2, Some((5, 6)))
page(&[(1, 1), (2, 2), (3, 3)], 2, None)
page(&[(1, 1)], 3, Some((1, 1)))
page(&[], 3, None)
