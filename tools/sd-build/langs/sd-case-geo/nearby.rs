//@note The method copy_in opens a COPY, and the places are written into it as lines of text. Postgres gives the plan as JSON, and serde_json reads it. The method simple_query gives every answer as text, which is just right for that.
//@varies The random places of Rust are others than those of Python, so the numbers differ a little and the order of the four ways is the same.
// Half a million places in a real Postgres, and one question: what is within 4 km of me? Four ways to find out.
use postgres::{Client, NoTls, SimpleQueryMessage};
use rand::{RngExt, SeedableRng, rngs::StdRng};
use serde_json::Value;
use std::io::Write;
use std::{env, error::Error};

const LETTERS: &[u8; 32] = b"0123456789bcdefghjkmnpqrstuvwxyz";
const LAT: f64 = 12.97;
const LON: f64 = 77.60;
const R: f64 = 4.0;

/// 5 letters out of 13 cuts of the longitude and 12 of the latitude.
fn geohash(lat: f64, lon: f64) -> String {
    let x = ((lon + 180.0) / 360.0 * f64::from(1 << 13)) as usize;
    let y = ((lat + 90.0) / 180.0 * f64::from(1 << 12)) as usize;
    let mut bits = 0;
    for i in (0..13).rev() {
        bits = bits << 1 | (x >> i & 1);
        if i > 0 {
            bits = bits << 1 | (y >> (i - 1) & 1);
        }
    }
    [20, 15, 10, 5, 0].iter().map(|i| char::from(LETTERS[bits >> i & 31])).collect()
}

fn fill(db: &mut Client) -> Result<(), Box<dyn Error>> {
    let mut random = StdRng::seed_from_u64(5);
    db.batch_execute("CREATE TABLE place (id int, lat float8, lon float8, cell text)")?;
    let mut out = db.copy_in("COPY place FROM STDIN")?;
    // spread over about 1,000 km in each direction
    for i in 0..500_000 {
        let (lat, lon) = (random.random_range(10.0..19.0), random.random_range(74.0..83.0));
        writeln!(out, "{i}\t{lat}\t{lon}\t{}", geohash(lat, lon))?;
    }
    out.finish()?;
    //@ An ordinary index on one number.
    db.batch_execute("CREATE INDEX by_lat ON place (lat)")?;
    //@ An ordinary index on the geohash text.
    db.batch_execute("CREATE INDEX by_cell ON place (cell)")?;
    //@ A tree of boxes for points.
    db.batch_execute("CREATE INDEX by_point ON place USING gist (point(lon, lat))")?;
    //@ The exact distance on a globe in kilometres. This is the ruler.
    db.batch_execute(
        "CREATE FUNCTION km(a float8, b float8, c float8, d float8) RETURNS float8 IMMUTABLE LANGUAGE sql AS
         'SELECT 12742 * asin(sqrt(sin(radians(c - a) / 2) ^ 2 + cos(radians(a)) * cos(radians(c)) * sin(radians(d - b) / 2) ^ 2))'",
    )?;
    db.batch_execute("VACUUM ANALYZE place")?;
    Ok(())
}

/// The rows that the ruler has thrown away, in this step of the plan and in all steps below it.
fn thrown(node: &Value) -> f64 {
    let here = node["Rows Removed by Filter"].as_f64().unwrap_or(0.0) * node["Actual Loops"].as_f64().unwrap_or(1.0);
    here + node["Plans"].as_array().map_or(0.0, |steps| steps.iter().map(thrown).sum())
}

fn explain(db: &mut Client, sql: &str) -> Result<Value, Box<dyn Error>> {
    let answer = db.simple_query(&format!("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}"))?;
    let text = answer.iter().find_map(|message| match message {
        SimpleQueryMessage::Row(row) => row.get(0),
        _ => None,
    });
    let mut plans: Value = serde_json::from_str(text.ok_or("no plan came back")?)?;
    Ok(plans[0]["Plan"].take())
}

/// Writes 500000 as 500,000.
fn thousands(n: u64) -> String {
    if n < 1000 { n.to_string() } else { format!("{},{:03}", thousands(n / 1000), n % 1000) }
}

fn main() -> Result<(), Box<dyn Error>> {
    let mut db = Client::connect(&env::var("SD_PG_DSN").unwrap_or("dbname=postgres user=postgres host=127.0.0.1".into()), NoTls)?;
    fill(&mut db)?;

    let dlat = R / 111.2; // one degree of latitude is about 111.2 km
    let dlon = dlat / 0.9744; // degrees of longitude are narrower here: cos(12.97)
    //@ Your cell and its neighbours, found by moving the point by one cell width.
    let cell = |i: f64, j: f64| format!("'{}'", geohash(LAT + i * 180.0 / 4096.0, LON + j * 360.0 / 8192.0));
    let nine: Vec<String> = [-1.0, 0.0, 1.0].iter().flat_map(|&i| [cell(i, -1.0), cell(i, 0.0), cell(i, 1.0)]).collect();
    // These numbers come from our own program, so they may stand in the text. What a user has typed must be sent as a parameter.
    let ring = format!("km({LAT}, {LON}, lat, lon) <= {R}");
    let strip = format!("lat BETWEEN {} AND {}", LAT - dlat, LAT + dlat);
    //@ A square around the circle. The ruler then removes the corners.
    let square = format!("box(point({}, {}), point({}, {}))", LON - dlon, LAT - dlat, LON + dlon, LAT + dlat);
    let ways = [
        ("every row", ring.clone()),
        ("a strip by latitude", format!("{strip} AND {ring}")),
        ("nine geohash cells", format!("cell IN ({}) AND {ring}", nine.join(", "))),
        ("a tree of boxes", format!("point(lon, lat) <@ {square} AND {ring}")),
    ];

    println!("way                    rows looked at    found    pages read");
    for (name, filter) in &ways {
        let sql = format!("SELECT id FROM place WHERE {filter}");
        let plan = explain(&mut db, &sql)?;
        let found = db.query(&sql, &[])?.len() as u64;
        let looked = found + thrown(&plan).round() as u64;
        let pages = plan["Shared Hit Blocks"].as_u64().unwrap_or(0) + plan["Shared Read Blocks"].as_u64().unwrap_or(0);
        println!("{name:22} {:>14}   {found:6}   {:>11}", thousands(looked), thousands(pages));
    }

    //@ The same tree can also answer: the nearest three, whatever the distance.
    let near = db.query("SELECT km($1, $2, lat, lon) FROM place ORDER BY point(lon, lat) <-> point($2, $1) LIMIT 3", &[&LAT, &LON])?;
    let near: Vec<String> = near.iter().map(|row| format!("{:.2} km", row.get::<_, f64>(0))).collect();
    println!("the three nearest: {}", near.join(", "));
    Ok(())
}
