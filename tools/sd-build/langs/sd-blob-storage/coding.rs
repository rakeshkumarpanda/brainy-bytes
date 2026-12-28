//@note A piece is an Option, and a lost one is None. The method rem_euclid is the remainder that stays positive, as % does in Python. The inverse comes from Fermat's rule: modulo a prime P, the number to the power of P - 2 is its inverse.
// Erasure coding with numbers you can follow: 4 pieces of data, 2 extra pieces, and any 4 of the 6 are enough.
const P: i64 = 257; // all sums are taken modulo this prime
const K: usize = 4;
const N: usize = 6;

type Piece = Option<i64>;

fn inverse(number: i64) -> i64 {
    (0..P - 2).fold(1, |result, _| result * number % P)
}

/// The one curve of degree K-1 through K points, read off at position x (Lagrange).
fn at(points: &[(i64, i64)], x: i64) -> i64 {
    let mut total = 0;
    for &(xi, yi) in points {
        let (mut top, mut bottom) = (1, 1);
        for &(xj, _) in points {
            if xj != xi {
                //@ The formula of Lagrange: each known point gets a weight that depends only on the positions.
                top = (top * (x - xj)).rem_euclid(P);
                bottom = (bottom * (xi - xj)).rem_euclid(P);
            }
        }
        //@ Division modulo a prime: multiply by the inverse.
        total += yi * top * inverse(bottom);
    }
    total % P
}

fn encode(data: &[u8]) -> Vec<i64> {
    let points: Vec<(i64, i64)> = (0..).zip(data.iter().map(|&y| i64::from(y))).collect(); // positions 0 to 3 carry the data itself
    //@ Two more points on the same curve are the extra pieces.
    let extra = (K..N).map(|x| at(&points, x as i64));
    points.iter().map(|&(_, y)| y).chain(extra).collect()
}

fn repair(pieces: &[Piece]) -> Option<Vec<i64>> {
    //@ It does not matter which four are left.
    let alive: Vec<(i64, i64)> = (0..).zip(pieces).filter_map(|(x, piece)| Some((x, (*piece)?))).take(K).collect();
    if alive.len() < K {
        return None;
    }
    Some((0..N).map(|x| at(&alive, x as i64)).collect())
}

/// Takes the pieces away whose bit is 1 in lost, so 0b10010 loses machines 1 and 4.
fn lose(row: &[i64], lost: u32) -> Vec<Piece> {
    row.iter().enumerate().map(|(x, &y)| if lost >> x & 1 == 1 { None } else { Some(y) }).collect()
}

fn main() {
    let rows: Vec<Vec<i64>> = b"photo-01".chunks(K).map(encode).collect();
    for r in &rows {
        println!("data {:?}  extra {:?}", &r[..K], &r[K..]);
    }
    let broken = lose(&rows[0], 0b10010);
    let shown: Vec<String> = broken.iter().map(|piece| piece.map_or("None".into(), |y| y.to_string())).collect();
    println!("machines 1 and 4 are gone: [{}]", shown.join(", "));
    println!("repaired:                  {:?}", repair(&broken).unwrap_or_default());
    for count in 1..=3 {
        //@ Every possible combination of lost machines is tested. Each number below 2 to the power of N stands for one.
        let ways: Vec<u32> = (0..1 << N).filter(|lost: &u32| lost.count_ones() == count).collect();
        let good = ways.iter().filter(|&&lost| rows.iter().all(|r| repair(&lose(r, lost)).as_ref() == Some(r))).count();
        println!("{count} machines lost: {good} of {} cases repaired", ways.len());
    }
    println!("space: {} times the data, three copies need 3.0 times", N as f64 / K as f64);
}
