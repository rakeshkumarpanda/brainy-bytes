# Real world Rust 4.2: serde, JSON, TOML and CSV. Follows serde.rs (derive Serialize and Deserialize, container and
# field attributes rename_all, default, skip_serializing_if, deny_unknown_fields, enum representations with tag),
# the serde_json docs (to_string_pretty, from_str, Value, the json! macro, error line and column), the toml crate
# docs (from_str into a struct, used by Cargo.toml itself), and the csv crate tutorial (Reader::from_reader,
# deserialize into structs). The Mars Climate Orbiter was lost in September 1999 because one team's software
# produced pound-force seconds and another expected newton seconds (NASA mishap report, November 1999).
# Outputs below are real runs with rustc 1.100.1, serde 1, serde_json 1, toml and csv 1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack

chapter('rs-serde')
K = RKit()
SJ = {'serde': '{ version = "1", features = ["derive"] }', 'serde_json': '1'}

K.code('json', r'''
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Debug)]
struct Student {
    name: String,
    age: u8,
    marks: Vec<u32>,
}

fn main() -> Result<(), serde_json::Error> {
    let s = Student { name: "Asha".into(), age: 12, marks: vec![91, 78, 85] };
    let text = serde_json::to_string(&s)?;             // Rust value to JSON text
    println!("{text}");
    println!("{}", serde_json::to_string_pretty(&s)?);

    let back: Student = serde_json::from_str(r#"{"name":"Ravi","age":13,"marks":[66,72]}"#)?;
    println!("{back:?}");                              // JSON text to a Rust value
    println!("average: {}", back.marks.iter().sum::<u32>() / back.marks.len() as u32);
    Ok(())
}
''', deps=SJ)

K.code('attrs', r'''
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Debug)]
#[serde(rename_all = "camelCase")]
struct Order {
    order_id: u32,
    customer_name: String,
    #[serde(default)]                                   // missing in JSON: use 0
    tip_amount: u32,
    #[serde(skip_serializing_if = "Option::is_none")]   // leave it out when None
    coupon: Option<String>,
    #[serde(rename = "items")]
    lines: Vec<String>,
}

fn main() {
    let o: Order = serde_json::from_str(r#"{"orderId": 7, "customerName": "Meera", "items": ["dosa", "tea"]}"#).unwrap();
    println!("{o:?}");
    println!("{}", serde_json::to_string(&o).unwrap());
}
''', deps=SJ)

K.code('errors', r'''
use serde::Deserialize;

#[derive(Deserialize, Debug)]
#[serde(deny_unknown_fields)]
struct Sensor {
    id: u32,
    celsius: f64,
}

fn main() {
    let inputs = [
        r#"{"id": 1, "celsius": 21.5}"#,
        r#"{"id": 2}"#,
        r#"{"id": "three", "celsius": 20.0}"#,
        r#"{"id": 4, "celsius": 19.0, "colour": "red"}"#,
        r#"{"id": 5, "celsius": 18.0"#,
    ];
    for text in inputs {
        match serde_json::from_str::<Sensor>(text) {
            Ok(s) => println!("ok: {s:?}"),
            Err(e) => println!("error: {e}"),
        }
    }
}
''', deps=SJ)

K.code('value', r'''
use serde_json::{json, Value};

fn main() {
    let reply: Value = serde_json::from_str(r#"
        {"city": "Pune", "temps": [24, 27, 22], "wind": {"kmh": 11}}
    "#).unwrap();
    println!("city: {}", reply["city"]);
    println!("second temp: {}", reply["temps"][1]);
    println!("wind: {} km/h", reply["wind"]["kmh"]);
    println!("missing key gives: {}", reply["rain"]);
    let made = json!({ "ok": true, "count": 3, "tags": ["new", "sale"] });
    println!("{made}");
}
''', deps=SJ)

K.code('enums', r'''
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Debug)]
#[serde(tag = "type", rename_all = "lowercase")]
enum Shape {
    Circle { r: f64 },
    Rect { w: f64, h: f64 },
}

fn main() {
    let shapes: Vec<Shape> = serde_json::from_str(r#"[
        {"type": "circle", "r": 1.0},
        {"type": "rect", "w": 2.0, "h": 3.0}
    ]"#).unwrap();
    for s in &shapes {
        let area = match s {
            Shape::Circle { r } => std::f64::consts::PI * r * r,
            Shape::Rect { w, h } => w * h,
        };
        println!("{s:?} has area {area:.2}");
    }
    println!("{}", serde_json::to_string(&shapes[1]).unwrap());
}
''', deps=SJ)

K.code('toml', r'''
use serde::Deserialize;

#[derive(Deserialize, Debug)]
struct Config {
    title: String,
    server: Server,
    #[serde(default)]
    features: Vec<String>,
}

#[derive(Deserialize, Debug)]
struct Server {
    host: String,
    port: u16,
}

fn main() {
    let text = r#"
title = "Brainy shop"
features = ["search", "cart"]

[server]
host = "127.0.0.1"
port = 8080
"#;
    let cfg: Config = toml::from_str(text).unwrap();
    println!("{} runs on {}:{}", cfg.title, cfg.server.host, cfg.server.port);
    println!("features: {:?}", cfg.features);
    let bad = toml::from_str::<Config>("title = \"x\"\n[server]\nhost = \"a\"\nport = 99999\n");
    println!("port 99999: {}", bad.unwrap_err().message());
}
''', deps={'serde': '{ version = "1", features = ["derive"] }', 'toml': '0.9'})

K.code('csv', r'''
use serde::Deserialize;

#[derive(Deserialize, Debug)]
struct Sale {
    item: String,
    qty: u32,
    price: f64,
}

fn main() -> Result<(), csv::Error> {
    let data = "item,qty,price\npen,3,10.5\nbook,1,250\n\"bag, blue\",2,499.99\n";
    let mut rdr = csv::Reader::from_reader(data.as_bytes());
    let mut total = 0.0;
    for row in rdr.deserialize() {
        let s: Sale = row?;
        println!("{:<10} {} x {:>7.2}", s.item, s.qty, s.price);
        total += s.qty as f64 * s.price;
    }
    println!("total: {total:.2}");
    Ok(())
}
''', deps={'serde': '{ version = "1", features = ["derive"] }', 'csv': '1'})

K.lesson('why', 'Turning data into text and back', f'''
{talk('Programs constantly swap data with other programs: a weather app gets JSON from a server, a game saves your progress to a file, Cargo reads Cargo.toml. Turning a value into text or bytes is called serialization, and reading it back is deserialization. In Rust, almost everyone uses serde for this. You add one derive line to your struct, and serde writes all the conversion code for many formats at once.')}
{scene('The Mars Climate Orbiter', '<p>In September 1999 NASA lost the Mars Climate Orbiter. One team’s software wrote thruster data in pound-force seconds, and another team’s software read the same numbers as newton seconds. The file looked fine, the numbers were just in the wrong unit, and the spacecraft flew too close to Mars. Data passed between programs needs a clear, checked shape. serde with typed structs checks names and types as the data arrives, and good teams put units in the field names, like <code>thrust_newton_seconds</code>.</p>')}
{setup('a serde project', [
    ('Add serde', '<code>cargo add serde --features derive</code>'),
    ('Add a format', '<code>cargo add serde_json</code> (or toml, csv, serde_yaml, bincode)'),
    ('Derive', 'Write <code>#[derive(Serialize, Deserialize)]</code> above your struct'),
])}
{run('json')}
''', kw=['serde', 'serialization', 'deserialization', 'JSON', 'serde_json', 'Serialize', 'Deserialize', 'Mars Climate Orbiter'])

K.lesson('attrs', 'Shaping the data with attributes', f'''
{talk('Real JSON rarely matches Rust naming. Web APIs often use camelCase like orderId, while Rust uses snake case like order_id. serde attributes bridge the gap without changing your code: rename all for the whole struct, rename for one field, default when a field may be missing, and skip serializing if to leave out empty values.')}
{run('attrs')}
{table(['Attribute', 'What it does'], [
    ['<code>#[serde(rename_all = "camelCase")]</code>', 'order_id becomes orderId in the text'],
    ['<code>#[serde(rename = "items")]</code>', 'One field gets a different name'],
    ['<code>#[serde(default)]</code>', 'Missing field uses Default (0, empty, false)'],
    ['<code>#[serde(skip_serializing_if = "Option::is_none")]</code>', 'Leave the field out when it is None'],
    ['<code>#[serde(deny_unknown_fields)]</code>', 'Extra fields are an error, good for config files'],
    ['<code>#[serde(skip)]</code>', 'Never read or write this field'],
])}
{viz('rsserde')}
''', kw=['rename_all', 'camelCase', 'rename', 'default', 'skip_serializing_if', 'deny_unknown_fields', 'Option'])

K.lesson('errors', 'When the data is wrong', f'''
{talk('Data from outside your program can be wrong in many ways: a field missing, a number sent as text, an extra field, a cut off file. serde checks all of it while reading and gives an error with the exact line and column, instead of letting bad data sneak into your program and crash it later. You handle it like any other Result.')}
{run('errors')}
{run('value')}
{note('serde_json::Value is handy for exploring unknown JSON, but you lose the checks. Indexing a missing key gives Null instead of an error. Move to a typed struct as soon as you know the shape.', 'warn')}
''', kw=['serde error', 'missing field', 'invalid type', 'unknown field', 'Value', 'json!', 'untyped JSON'])

K.lesson('formats', 'Enums, TOML and CSV', f'''
{talk('Because serde separates your types from the format, the same derive works for JSON, TOML, CSV, YAML and binary formats. Enums can be written in several shapes, and tag equals type is the one most APIs use. TOML is the format of Cargo.toml and is great for config files people edit by hand. CSV is what spreadsheets export.')}
{run('enums')}
{run('toml')}
{run('csv')}
{versus('Which format', ['', 'JSON', 'TOML', 'CSV', 'bincode or postcard'], [
    ['Good for', 'Web APIs', 'Config files', 'Tables and spreadsheets', 'Fast binary storage'],
    ['People can read it', 'Yes', 'Yes, very easily', 'Yes', 'No'],
    ['Crate', 'serde_json', 'toml', 'csv', 'bincode, postcard'],
], 'One derive line works with all of them.')}
{ladder(
    '<p>serde converts Rust values to text and back. Add derive(Serialize, Deserialize).</p>',
    '<p>serde_json to_string and from_str. Attributes rename fields, give defaults and skip empty values.</p>',
    '<p>Bad input becomes a clear error with line and column. Value handles unknown JSON. toml and csv use the same derives.</p>',
    '<p>serde’s data model has 29 types, and each format maps to it. Zero copy deserialization borrows &amp;str from the input with #[serde(borrow)]. simd-json and sonic-rs parse JSON with SIMD for very high speed.</p>')}
''', kw=['tagged enum', 'TOML', 'toml', 'CSV', 'csv', 'bincode', 'YAML', 'formats'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>serde</b> with derive(Serialize, Deserialize) handles many formats.',
    '<b>serde_json</b>: to_string, to_string_pretty, from_str, Value and json!.',
    '<b>Attributes</b>: rename_all, rename, default, skip_serializing_if, deny_unknown_fields.',
    'Wrong data becomes a <b>Result error</b> with line and column, not a crash later.',
    '<b>toml</b> for config, <b>csv</b> for tables, the same derives for all.'],
    'Real world Rust 4.3: web servers and HTTP clients.')}
{files('Three tasks without crates: read key=value config lines, write simple JSON by hand, and split a CSV line with quotes.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is serialization?', ['Sorting data', 'Turning a value into text or bytes', 'Encrypting data', 'Deleting data'], 1, 'Value to text.', 'Deserialization goes back.')
K.quiz('e', 'Which derive lets serde write a struct as JSON?', ['Debug', 'Serialize', 'Clone', 'Display'], 1, 'Serialize.', 'Deserialize reads it back.')
K.quiz('e', 'Which crate reads and writes JSON with serde?', ['serde_json', 'clap', 'tokio', 'csv'], 0, 'serde_json.', 'toml and csv for other formats.')
K.quiz('m', 'Your JSON uses orderId but your field is order_id. What helps?', ['Rename the field in Rust', '#[serde(rename_all = "camelCase")]', 'Use Value', 'Nothing works'], 1, 'rename_all.', 'Keeps Rust names idiomatic.')
K.quiz('m', 'What does #[serde(default)] do?', ['Makes the field required', 'Uses Default when the field is missing', 'Deletes the field', 'Sets it to None'], 1, 'Default.', '0, empty or false.')
K.quiz('m', 'An Option field is missing in the JSON. What do you get?', ['An error', 'None', 'A panic', 'An empty string'], 1, 'None.', 'Option fields are optional.')
K.quiz('m', 'What does reply["rain"] give on a serde_json::Value without that key?', ['An error', 'Null', 'A panic', '0'], 1, 'Null.', 'Typed structs would catch it.')
K.quiz('h', 'Which attribute makes extra unexpected fields an error?', ['#[serde(skip)]', '#[serde(deny_unknown_fields)]', '#[serde(strict)]', '#[serde(flatten)]'], 1, 'deny_unknown_fields.', 'Good for catching typos in config.')
K.quiz('h', 'What does #[serde(tag = "type")] on an enum produce?', ['A number', 'An object with a "type" field naming the variant', 'A string only', 'An array'], 1, 'Internally tagged.', 'The usual API style.')
K.quiz('h', 'Why can the same derive work for JSON, TOML and CSV?', ['Magic', 'serde separates your types from the format through its data model', 'They are the same format', 'It cannot'], 1, 'Data model.', 'Each format implements a Serializer.')
K.quiz('x', 'What was mixed up in the Mars Climate Orbiter loss?', ['Dates', 'Units: pound-force seconds versus newton seconds', 'File names', 'Time zones'], 1, 'Units.', 'September 1999.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Student marks are [66, 72]. What integer average does the json example print?', '69', 'Sum divided by count.', ['66 + 72 = 138.', '138 / 2.', eq('69')], check=69)
K.calc('e', 'In the csv example, what is the cost of the pen row (qty 3, price 10.5)?', '31.5', 'Multiply.', ['3 × 10.5.', 'f64 maths.', eq('31.5')], check=31.5)
K.calc('m', 'What is the full CSV total: 3 × 10.5 + 1 × 250 + 2 × 499.99?', '1281.48', 'Add the rows.', ['31.5 + 250 = 281.5.', '2 × 499.99 = 999.98, plus 281.5.', eq('1281.48')], check=1281.48)
K.calc('m', 'A rect of w 2 and h 3. What area is printed?', '6', 'w × h.', ['2 × 3.', 'Printed as 6.00.', eq('6')], check=6)
K.calc('h', 'A circle of r 1. Area rounded to 2 decimals?', '3.14', 'π r².', ['π × 1 × 1.', '3.14159... rounds to 3.14.', eq('3.14')], check=3.14)
K.calc('h', 'One pound-force second is about 4.448 newton seconds. A value of 10 read in the wrong unit is off by a factor of what? Round to 3 decimals.', '4.448', 'The ratio.', ['The number stays 10, the meaning changes.', 'Real impulse is 44.48 not 10.', eq('4.448 times')], check=4.448)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('config', 'e', 'Read key=value lines',
         '<p>Write <code>parse_config(text: &amp;str) -&gt; Vec&lt;(String, String)&gt;</code>. Each line looks like <code>key = value</code>. Trim spaces, skip empty lines and lines starting with <code>#</code>, and skip lines without an = sign.</p>',
         '''
fn parse_config(text: &str) -> Vec<(String, String)> {
    todo!()
}
''', [('parse_config("# shop\\nhost = 127.0.0.1\\n\\nport=8080\\nbroken")', '[("host", "127.0.0.1"), ("port", "8080")]'), ('parse_config("")', '[]')],
         '''
fn parse_config(text: &str) -> Vec<(String, String)> {
    text.lines()
        .map(str::trim)
        .filter(|l| !l.is_empty() && !l.starts_with('#'))
        .filter_map(|l| l.split_once('='))
        .map(|(k, v)| (k.trim().to_string(), v.trim().to_string()))
        .collect()
}
''', 'lines, trim, filter comments and blanks, then split_once on =.', '<p>split_once returns None when there is no =, so filter_map drops those lines for free.</p>')
K.assign('tojson', 'm', 'Write JSON by hand',
         '<p>Write <code>to_json(name: &amp;str, age: u8, tags: &amp;[&amp;str]) -&gt; String</code> that produces compact JSON exactly like serde_json would, for example <code>{"name":"Asha","age":12,"tags":["a","b"]}</code>. Put a backslash before any double quote inside a text value.</p>',
         '''
fn to_json(name: &str, age: u8, tags: &[&str]) -> String {
    todo!()
}
''', [('to_json("Asha", 12, &["a", "b"])', '"{\\"name\\":\\"Asha\\",\\"age\\":12,\\"tags\\":[\\"a\\",\\"b\\"]}"'), ('to_json("Ravi", 9, &[])', '"{\\"name\\":\\"Ravi\\",\\"age\\":9,\\"tags\\":[]}"'), ('to_json("say \\"hi\\"", 1, &[])', '"{\\"name\\":\\"say \\\\\\"hi\\\\\\"\\",\\"age\\":1,\\"tags\\":[]}"')],
         '''
fn quote(s: &str) -> String {
    format!("\\"{}\\"", s.replace('\\\\', "\\\\\\\\").replace('"', "\\\\\\""))
}

fn to_json(name: &str, age: u8, tags: &[&str]) -> String {
    let tags: Vec<String> = tags.iter().map(|t| quote(t)).collect();
    format!("{{\\"name\\":{},\\"age\\":{},\\"tags\\":[{}]}}", quote(name), age, tags.join(","))
}
''', 'A small quote helper that escapes backslash and double quote, then one format! with doubled braces.', '<p>This is why everyone uses serde_json: escaping, numbers, Unicode and nesting all have rules, and it handles every one.</p>')
K.assign('csvline', 'h', 'Split a CSV line',
         '<p>Write <code>split_csv(line: &amp;str) -&gt; Vec&lt;String&gt;</code>. Fields are separated by commas, but a field inside double quotes may contain commas, and the quotes are removed.</p>',
         '''
fn split_csv(line: &str) -> Vec<String> {
    todo!()
}
''', [('split_csv("pen,3,10.5")', '["pen", "3", "10.5"]'), ('split_csv("\\"bag, blue\\",2,499.99")', '["bag, blue", "2", "499.99"]'), ('split_csv("a,,b")', '["a", "", "b"]')],
         '''
fn split_csv(line: &str) -> Vec<String> {
    let mut out = Vec::new();
    let mut cur = String::new();
    let mut quoted = false;
    for ch in line.chars() {
        match ch {
            '"' => quoted = !quoted,
            ',' if !quoted => out.push(std::mem::take(&mut cur)),
            _ => cur.push(ch),
        }
    }
    out.push(cur);
    out
}
''', 'Walk the characters with a quoted flag. A comma ends a field only when not quoted.', '<p>std::mem::take hands over the current field and leaves an empty String behind, ready for the next one.</p>')

K.must('serde', 'derive(Serialize, Deserialize) once, then use any format crate.')
K.must('serde_json', 'to_string, to_string_pretty, from_str, Value and json! for unknown shapes.')
K.must('Attributes', 'rename_all, rename, default, skip_serializing_if, deny_unknown_fields, tag for enums.')
K.must('Errors', 'Bad input is a Result error with line and column. Handle it, never unwrap user data.')
K.must('Formats', 'toml for config, csv for tables, bincode or postcard for compact binary.')

T = K.topic(
    slug='rs-serde', topic='rs-serde', step=(1, 'Tools and data', 'rs-r1', 'Command line programs, files and data formats.', 'Advanced'),
    title='serde: JSON, TOML and CSV', short='serde', badge='4.2', minutes=55,
    lead='Turn Rust values into JSON, TOML and CSV and back with serde, shape field names with attributes, handle bad input safely, and explore unknown JSON.',
    desc='Rust serde, Serialize, Deserialize, serde_json, to_string_pretty, from_str, Value, json!, rename_all, camelCase, default, skip_serializing_if, deny_unknown_fields, tagged enum, toml, csv, Mars Climate Orbiter',
    summary='serde derive, JSON, attributes, errors, TOML and CSV.',
    keywords=['serde', 'JSON', 'TOML', 'CSV', 'Serialize', 'Deserialize'],
    recap='<p>serde turns Rust values into JSON, TOML, CSV and more with one derive. Attributes match outside naming, and bad input becomes a clear error instead of a hidden bug.</p>',
    added='2026-12-03')
