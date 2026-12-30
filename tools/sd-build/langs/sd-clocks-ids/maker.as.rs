//== starter
use std::collections::HashSet;

/// None stands in the list where no id could be made.
fn make_ids(times: &[i64], machine: i64, patience: i64) -> Vec<Option<i64>> {
    // your code here
    vec![]
}

/// Writes the ids as texts, so that the tests can compare them.
fn show(ids: &[Option<i64>]) -> Vec<String> {
    ids.iter().map(|id| id.map_or("None".to_string(), |id| id.to_string())).collect()
}

fn last_three(ids: &[Option<i64>]) -> &[Option<i64>] {
    &ids[ids.len().saturating_sub(3)..]
}

fn different(ids: &[Option<i64>]) -> usize {
    ids.iter().collect::<HashSet<_>>().len()
}
//== solution
use std::collections::HashSet;

/// None stands in the list where no id could be made.
fn make_ids(times: &[i64], machine: i64, patience: i64) -> Vec<Option<i64>> {
    let (mut last, mut counter) = (-1, 0);
    let mut out = vec![];
    for &now in times {
        if last - now > patience {
            out.push(None);
            continue;
        }
        if now > last {
            (last, counter) = (now, 0);
        } else {
            counter += 1;
            if counter == 16 {
                (last, counter) = (last + 1, 0);
            }
        }
        out.push(Some(last * 1024 + machine * 16 + counter));
    }
    out
}

/// Writes the ids as texts, so that the tests can compare them.
fn show(ids: &[Option<i64>]) -> Vec<String> {
    ids.iter().map(|id| id.map_or("None".to_string(), |id| id.to_string())).collect()
}

fn last_three(ids: &[Option<i64>]) -> &[Option<i64>] {
    &ids[ids.len().saturating_sub(3)..]
}

fn different(ids: &[Option<i64>]) -> usize {
    ids.iter().collect::<HashSet<_>>().len()
}
//== tests
show(&make_ids(&[5, 5, 6], 3, 0))
show(&make_ids(&[10, 8, 10], 0, 5))
show(&make_ids(&[10, 2, 11], 0, 5))
show(last_three(&make_ids(&[1; 18], 1, 1)))
different(&make_ids(&[1; 100], 1, 99))
