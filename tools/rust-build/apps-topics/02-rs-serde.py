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
<h3>Flat packed furniture</h3>
<p>A wardrobe does not fit through the stairwell. So it is taken apart, put into a flat parcel, carried upstairs and put together again. For this to work both sides must know the same plan: how many boards, which screw goes where. If the plan is missing or if it is for a different wardrobe, you are standing there with 40 parts.</p>
<p>A value in a program is the standing wardrobe. It lies in memory, with addresses and rooms of its own. You cannot send this through a cable, and you cannot put it into a file. It has to become a row of characters first. This is called serialising. On the other side it becomes a value again, and that is deserialising.</p>
<p>The package <code>serde</code> does both, and its name is put together from these two words. The plan is your struct.</p>
{scene('The Mars Climate Orbiter', '<p>In September 1999 NASA lost the Mars Climate Orbiter. One team’s software wrote thruster data in pound-force seconds, and another team’s software read the same numbers as newton seconds. The file looked fine, the numbers were just in the wrong unit, and the spacecraft flew too close to Mars. Data passed between programs needs a clear, checked shape. serde with typed structs checks names and types as the data arrives, and good teams put units in the field names, like <code>thrust_newton_seconds</code>.</p>')}
<h3>What this has to do with us</h3>
<p>There the numbers were fine, and so were the names. What was missing was the unit. No package can add this for you. But you can put it into the names: <code>weight_g</code>, <code>duration_ms</code>, <code>price_cent</code>. The person on the other side sees it, even without reading instructions. Or you can go one step further and give it a type of its own, as in the chapter on structs.</p>
{setup('a serde project', [
    ('Add serde', '<code>cargo add serde --features derive</code>'),
    ('Add a format', '<code>cargo add serde_json</code> (or toml, csv, serde_yaml, bincode)'),
    ('Derive', 'Write <code>#[derive(Serialize, Deserialize)]</code> above your struct'),
])}
{run('json')}
<h3>There and back</h3>
<p>One line above the struct, and it can do both. <code>to_string</code> makes a line of text out of Asha, and <code>to_string_pretty</code> makes the same with line breaks, for people. Then a text comes from outside, and out of it a real <code>Student</code> is made with a number as age and a list of marks. The average of 66 and 72 is 69.</p>
<p>Notice how little JSON knows: texts, numbers, yes and no, nothing, lists, and things with names. That an age has to lie between 0 and 255 is not written there. This knowledge is in your struct, and <code>serde</code> checks it when unpacking.</p>
<h3>Why two packages</h3>
<p><code>serde</code> itself does not know any JSON. It only knows how one goes through the boxes of a struct. The second package, <code>serde_json</code>, knows how to write down a number or a text in JSON. Because of this split the same <code>derive</code> also works for TOML, CSV and a dozen others. If you change the format, you change one line and not your structs.</p>
<h3>Nested things</h3>
<p>A student has a name, but also an address, and the address has a street and a town. In Rust this is a struct within a struct, and in JSON curly brackets within curly brackets. As long as both have the <code>derive</code>, you do not have to do anything else. It goes down as many levels as you like.</p>
<p>Lists, maps and boxes work by themselves as well. A <code>Vec</code> becomes square brackets, a <code>HashMap&lt;String, u32&gt;</code> becomes a thing with names, and an <code>Option</code> becomes the value or <code>null</code>. A pair becomes a list with two entries. Once you have seen these five, you can write down the struct for nearly any JSON just by looking at it.</p>
<p>If the outer brackets annoy you, there is <code>#[serde(flatten)]</code>. It lays the boxes of an inner struct directly into the outer one. This is handy if ten kinds of messages all begin with the same three boxes.</p>
''', kw=['serde', 'serialization', 'deserialization', 'JSON', 'serde_json', 'Serialize', 'Deserialize', 'Mars Climate Orbiter'])

K.lesson('attrs', 'Shaping the data with attributes', f'''
<h3>The interpreter for small differences</h3>
<p>Your cousin writes the date with the month first, and you write the day first. You mean the same thing. Somebody in between who knows this saves you a lot of trouble.</p>
<p>Between a Rust program and a website there are such small differences. In Rust one writes <code>order_id</code>, in JavaScript <code>orderId</code>. Sometimes a box is missing on the other side. Sometimes it has a name that is of no use to you. You do not change your struct for this, you stick small notes on the boxes.</p>
{run('attrs')}
<h3>Following the four notes</h3>
<p>On the outside it says that all the names are written in the JavaScript way. So <code>order_id</code> finds the <code>orderId</code>.</p>
<p><code>tip_amount</code> was not in the text, and with <code>default</code> it becomes 0. Without this note there would be an error. <code>coupon</code> is an <code>Option</code>, and there a missing one automatically becomes <code>None</code>. And <code>lines</code> is called <code>items</code> outside.</p>
<p>When writing back, you see the opposite: the coupon does not appear at all, because there is none, and it should be left out in that case. Compare the two: the tip with 0 is written.</p>
{table(['Attribute', 'What it does'], [
    ['<code>#[serde(rename_all = "camelCase")]</code>', 'order_id becomes orderId in the text'],
    ['<code>#[serde(rename = "items")]</code>', 'One field gets a different name'],
    ['<code>#[serde(default)]</code>', 'Missing field uses Default (0, empty, false)'],
    ['<code>#[serde(skip_serializing_if = "Option::is_none")]</code>', 'Leave the field out when it is None'],
    ['<code>#[serde(deny_unknown_fields)]</code>', 'Extra fields are an error, good for config files'],
    ['<code>#[serde(skip)]</code>', 'Never read or write this field'],
])}
{viz('rsserde')}
<h3>Playing with the text</h3>
<p>In the animation you can change the JSON and watch which box is filled and how. Enter an age of 300. It is a valid number and valid JSON, but the box is a <code>u8</code>, and this ends at 255. Write &ldquo;twelve&rdquo;. Leave out <code>tags</code>, once with and once without the tick on <code>default</code>. Add an extra box and switch on <code>deny_unknown_fields</code>.</p>
<p>Think about each of these for a moment: would you have written a check for this. With most of them people honestly have to say no.</p>
<h3>Strict or lenient with extra boxes</h3>
<p>By default <code>serde</code> ignores what it does not know. For answers from a server this is right. If tomorrow they add a box, your program should not stop because of it.</p>
<p>For a settings file it is the other way round. If somebody writes <code>prot = 9090</code> instead of <code>port</code>, then with the lenient way nothing happens, the program runs on the standard port, and the person searches for an hour. With <code>deny_unknown_fields</code> it says at the start: unknown field <code>prot</code>, expected <code>port</code>. So: lenient towards machines, strict towards people.</p>
<h3>Changing something later on</h3>
<p>Files live longer than programs. Last year&rsquo;s file does not know the box that you add today. So give new boxes a <code>default</code>, and never change the meaning of an old one. If you want to rename something, <code>#[serde(alias = "old_name")]</code> helps, and it accepts both. This way version 5 of your program can still read what version 1 wrote.</p>
<h3>Dates, and other things without a shape</h3>
<p>JSON has no dates. So everybody writes them the way they like: &ldquo;03/04/2026&rdquo;, &ldquo;2026-04-03&rdquo;, or as the number of seconds since 1970. With the first one nobody knows whether it is the third of April or the fourth of March.</p>
<p>There is an agreement that you should stick to: year, month, day, from large to small, <code>2026-04-03T09:30:00Z</code>. The Z at the end says that it is world time. The packages <code>chrono</code> and <code>jiff</code> can read and write it with <code>serde</code> without you having to do anything. If somebody sends a different form, you write a small function and hang it on the box with <code>#[serde(with = "...")]</code>.</p>
<p>Very large numbers are a second trap. JavaScript can only represent whole numbers exactly up to 9,007,199,254,740,991. If your numbers are larger, for example random ones with 64 bits, send them as text. Otherwise on the website the last digits change, and it looks as though the order did not exist.</p>
''', kw=['rename_all', 'camelCase', 'rename', 'default', 'skip_serializing_if', 'deny_unknown_fields', 'Option'])

K.lesson('errors', 'When the data is wrong', f'''
<h3>The customs officer who writes down the reason</h3>
<p>If a parcel is not let through, it matters what is written on the slip. &ldquo;Refused&rdquo; does not help anybody. &ldquo;The value is missing on line 9&rdquo; does.</p>
{run('errors')}
<h3>Five parcels</h3>
<p>The first goes through. With the second <code>celsius</code> is missing. With the third there is a word instead of a number. With the fourth there is one box too many, and this one is set to strict. With the fifth the closing bracket is missing, the text stops in the middle.</p>
<p>Each message says what, and with line and column where. For a program that receives such data from others this is worth gold. You can send the message on, and the other side knows what to repair.</p>
<h3>What the check does not see</h3>
<p>A temperature of 9,000 degrees is a decimal number and gets through. A name that consists only of spaces is a text. An end date before the start date is two dates. <code>serde</code> checks the shape, not the sense.</p>
<p>There is a fine way of connecting both. With <code>#[serde(try_from = "RawSensor")]</code> you say: first read the raw version, then call my function that checks the sense and may say no. After that a <code>Sensor</code> in your program is always a sensible one, and nobody can get past the check. You know the idea from the chapter on modules.</p>
{run('value')}
<h3>If you do not know the plan</h3>
<p>Sometimes you get something and do not know what is in it. For this there is <code>Value</code>, an enum with all the kinds that JSON knows. You can feel your way along with square brackets. City, second temperature, wind.</p>
<p>Look at the fourth line: a key that does not exist gives <code>null</code> and no error. So you will not notice a typing mistake. And <code>made</code> shows that <code>json!</code> lets you write JSON directly in the code. In the output the names are in alphabetical order, as this kind of storage sorts them.</p>
{note('serde_json::Value is handy for exploring unknown JSON, but you lose the checks. Indexing a missing key gives Null instead of an error. Move to a typed struct as soon as you know the shape.', 'warn')}
<h3>From exploring to a struct</h3>
<p>A sensible way of working: first fetch the answer as a <code>Value</code> and print it nicely. Look at two or three real ones, including an odd one. Then write the struct with only those boxes that you need. The rest is ignored. An answer with 140 boxes often becomes a struct with six.</p>
<h3>Say where it was</h3>
<p>"missing field <code>celsius</code> at line 1 column 9" is good if there is one file. If 300 files are read, the most important thing is missing, namely the name. So add it: with <code>anyhow</code> it is <code>.with_context(|| format!("reading {{path}}"))</code>. Then the message says both, which file and what in it.</p>
<p>In lists it is similar. If out of 5,000 rows one is wrong, should all of it fail. For an import that a person is watching, it is more pleasant to read them all, count the good ones and show the bad ones with their line number. With CSV this is easy, since the reader hands out the rows one by one, and each one is a <code>Result</code> of its own. A chain with <code>partition</code>, as in the chapter on iterators, makes two heaps out of them.</p>
''', kw=['serde error', 'missing field', 'invalid type', 'unknown field', 'Value', 'json!', 'untyped JSON'])

K.lesson('formats', 'Enums, TOML and CSV', f'''
<h3>The same wardrobe in different boxes</h3>
<p>Whether you wrap something in paper, in foil or in a wooden box depends on where it is going. The wardrobe stays the same.</p>
{run('enums')}
<h3>Several kinds in one list</h3>
<p>A list with circles and rectangles. In JSON there is no enum, so one has to agree on how to recognise which is which. With <code>tag = "type"</code> there is a box in it that names the kind. The area of the circle is 3.14, of the rectangle 6.</p>
<p>This is by far the most common form on the web, and you will meet it in messages of all kinds: <code>{{"type": "payment_received", ...}}</code>. In Rust it becomes a real enum, and with <code>match</code> nobody forgets a kind. If one day a new kind arrives that you do not know, the reading fails. If you would rather ignore it, add a variant with <code>#[serde(other)]</code>.</p>
{run('toml')}
<h3>Settings that people write</h3>
<p>TOML is made for people who write something by hand. There are sections in square brackets, and there may be comments. JSON does not allow any comments, and that alone is a reason not to use it for settings.</p>
<p>The last line shows what a type is good for. Port 99999 does not exist, the highest is 65535. As the box is a <code>u16</code>, the program says so at the start, and not at two in the morning when it wants to open the port.</p>
{run('csv')}
<h3>Tables</h3>
<p>CSV looks simple: one line per row, commas in between. Then somebody writes &ldquo;bag, blue&rdquo; with a comma in the name, and whoever cuts at every comma has one column too many. The package knows the rule with the quotation marks. 3 times 10.50, once 250 and twice 499.99 are 1,281.48.</p>
<p>So never cut CSV yourself with <code>split(',')</code>. It works with your three test lines and fails with the first real customer.</p>
<p>For amounts of money, by the way, <code>f64</code> is fine in an example and wrong in a cash register. Count in cents, or take a package for decimal numbers.</p>
{versus('Which format', ['', 'JSON', 'TOML', 'CSV', 'bincode or postcard'], [
    ['Good for', 'Web APIs', 'Config files', 'Tables and spreadsheets', 'Fast binary storage'],
    ['People can read it', 'Yes', 'Yes, very easily', 'Yes', 'No'],
    ['Crate', 'serde_json', 'toml', 'csv', 'bincode, postcard'],
], 'One derive line works with all of them.')}
<h3>How large is it and how fast</h3>
<p>A number with 4 bytes takes up to 10 characters in JSON, and in addition the name of its box in every single record. A list with 1 million measurements of the kind <code>{{"id":1,"celsius":21.5}}</code> is about 28 megabytes. In a binary format it is 12 or less, and reading it is several times faster.</p>
<p>Still, begin with JSON. You can read it, every tool can open it, and <code>serde_json</code> manages several hundred megabytes per second. Only when it is about millions of records between two programs that both belong to you does it make sense to switch. And thanks to <code>serde</code> the change is one line.</p>
<h3>Data from people you do not know</h3>
<p>If the text comes from the open internet, a bit of caution is needed. Somebody can send a list with a billion entries, and your program will dutifully rent memory until there is none left. So limit the length before reading. For a web server this is a setting, as you will see in the next chapter.</p>
<p>Somebody can also nest brackets ten thousand levels deep. <code>serde_json</code> gives up at 128 and reports an error, instead of the tray overflowing. You do not need to do anything about this, but it is good to know why such a message exists.</p>
<p>And pass on only what you mean to. If you write out a whole user from the database, the box with the password fingerprint goes along too. Put <code>#[serde(skip_serializing)]</code> on it, or better, use a separate struct for what goes out. Then a new secret box cannot slip out by accident.</p>
<h3>A second example: the recipes of the bakery school in Gaziantep</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Elif looks after the recipes of a bakery school in Gaziantep. There are 430 of them. Up to now they were in a table, and each baker had a copy.</p>
<p>The school wants to have them as files that a tablet in the bakery can show and that the scales can read. Elif begins with a struct: name, ingredients, steps. An ingredient has a name and an amount.</p>
<p>The first 50 go through without trouble. Then the amounts begin: &ldquo;200&rdquo;, &ldquo;200 g&rdquo;, &ldquo;2 spoons&rdquo;, &ldquo;a little&rdquo;. The box is a number, and <code>serde</code> refuses. At first Elif is annoyed. Then it turns out that the message is right. The scales cannot weigh &ldquo;a little&rdquo;. So <code>amount</code> becomes an enum: grams, pieces, spoons, to taste. For 38 recipes somebody has to go to the baker and ask. For 11 of them nobody could agree.</p>
<p>Then comes the unit. One recipe calls for 5 of salt. For the scales that is 5 grams, for the person who wrote it, it was 5 spoons. Nobody had noticed for years, because everyone knew it. After that the box is called <code>grams</code>, and no longer <code>amount</code>.</p>
<p>In the summer the school adds allergens. The new box gets a <code>default</code>, so that all the old files can still be read. A week later somebody asks: does an empty list mean &ldquo;contains none&rdquo; or &ldquo;nobody has checked&rdquo;. For somebody with a nut allergy that is not a small difference. So it becomes an <code>Option</code>: <code>None</code> is not checked, <code>Some</code> with an empty list is checked and free of them. The tablet shows the first in orange.</p>
<p>At the end of the year Elif counts. In 430 recipes 61 mistakes had been found, and 55 of them by the types and not by a human being.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>serde converts Rust values to text and back. Add derive(Serialize, Deserialize).</p>',
    '<p>serde_json to_string and from_str. Attributes rename fields, give defaults and skip empty values.</p>',
    '<p>Bad input becomes a clear error with line and column. Value handles unknown JSON. toml and csv use the same derives.</p>',
    '<p>serde’s data model has 29 types, and each format maps to it. Zero copy deserialization borrows &amp;str from the input with #[serde(borrow)]. simd-json and sonic-rs parse JSON with SIMD for very high speed.</p>')}
<h3>A wrong belief: data that I wrote myself is always right</h3>
<p>The file was written by your program last week, so why check it. Since then the disk was full once and half of the file is missing. Somebody opened it in an editor. A colleague is using the older version of the program. The check costs you nothing, it is included anyway. What you have to do is only not to write <code>unwrap()</code> behind it, but to say what should happen in this case.</p>
''', kw=['tagged enum', 'TOML', 'toml', 'CSV', 'csv', 'bincode', 'YAML', 'formats'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: take a receipt from the supermarket and write it down as JSON. Which boxes does it have, which of them can be missing, where is a list, where is a unit not written. Then ask somebody else to do the same without having seen yours. The differences between the two are the reason why there have to be agreed shapes.</p>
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
