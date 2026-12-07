# Ownership and data 1.4: enums and pattern matching. Follows The Rust Programming Language chapter 6 (defining enums,
# variants with data, IpAddr and Message, impl on enums, Option<T> instead of null, match with Coin and UsState, binding
# values in patterns, matching Option, exhaustive matches, catch all and _ placeholders, if let and let else), the Rust
# Reference on patterns (or patterns, ranges, guards) and the std::matches! macro. Tony Hoare called the null reference
# his "billion dollar mistake" at QCon London 2009. let else is stable since Rust 1.65 (November 2022).
# Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-enums')
K = RKit()

K.code('ip', r'''
#[derive(Debug)]
enum IpAddr {
    V4(u8, u8, u8, u8),
    V6(String),
}

#[derive(Debug)]
enum Message {
    Quit,                          // no data
    Move { x: i32, y: i32 },       // named fields, like a struct
    Write(String),                 // one String
    ChangeColor(i32, i32, i32),    // three numbers
}

impl Message {
    fn describe(&self) -> String {
        match self {
            Message::Quit => String::from("quit"),
            Message::Move { x, y } => format!("move to ({x}, {y})"),
            Message::Write(text) => format!("write '{text}'"),
            Message::ChangeColor(r, g, b) => format!("colour {r},{g},{b}"),
        }
    }
}

fn main() {
    let home = IpAddr::V4(127, 0, 0, 1);
    let loopback = IpAddr::V6(String::from("::1"));
    println!("{home:?} and {loopback:?}");

    let msgs = [Message::Quit, Message::Move { x: 3, y: 4 }, Message::Write(String::from("hi")), Message::ChangeColor(0, 160, 255)];
    for m in &msgs {
        println!("{}", m.describe());
    }
}
''')

K.code('coin', r'''
#[derive(Debug)]
enum UsState {
    Alabama,
    Alaska,
}

enum Coin {
    Penny,
    Nickel,
    Dime,
    Quarter(UsState),
}

fn value_in_cents(coin: Coin) -> u8 {
    match coin {
        Coin::Penny => {
            println!("Lucky penny!");
            1
        }
        Coin::Nickel => 5,
        Coin::Dime => 10,
        Coin::Quarter(state) => {
            println!("State quarter from {state:?}!");
            25
        }
    }
}

fn main() {
    let total = value_in_cents(Coin::Penny) + value_in_cents(Coin::Dime)
        + value_in_cents(Coin::Quarter(UsState::Alaska));
    println!("total: {total} cents");
    let _ = UsState::Alabama;
}
''')

K.code('option', r'''
fn plus_one(x: Option<i32>) -> Option<i32> {
    match x {
        None => None,
        Some(i) => Some(i + 1),
    }
}

fn main() {
    let five = Some(5);
    let six = plus_one(five);
    let none = plus_one(None);
    println!("{six:?} {none:?}");

    let names = ["Asha", "Ravi"];
    let found = names.iter().position(|&n| n == "Ravi");   // Option<usize>
    println!("Ravi is at {found:?}, Meera is at {:?}", names.iter().position(|&n| n == "Meera"));
    println!("or a default: {}", found.unwrap_or(0));
}
''')

K.code('noadd', r'''
fn main() {
    let x: i8 = 5;
    let y: Option<i8> = Some(5);
    let sum = x + y;
}
''', fail=True)

K.code('nonexh', r'''
fn plus_one(x: Option<i32>) -> Option<i32> {
    match x {
        Some(i) => Some(i + 1),
    }
}

fn main() {
    println!("{:?}", plus_one(Some(1)));
}
''', fail=True)

K.code('dice', r'''
fn describe(roll: u8) -> &'static str {
    match roll {
        1 => "ouch, a one",
        2 | 3 => "small",
        4..=5 => "good",
        6 => "a six, roll again",
        _ => "not a die value",
    }
}

fn main() {
    for roll in [1, 3, 5, 6, 9] {
        println!("{roll}: {}", describe(roll));
    }
    let n = 42;
    let kind = match n {
        x if x % 2 == 0 => "even",
        _ => "odd",
    };
    println!("{n} is {kind}");
}
''')

K.code('iflet', r'''
fn parse_age(text: &str) -> Option<u8> {
    text.trim().parse().ok()
}

fn greet(text: &str) -> String {
    let Some(age) = parse_age(text) else {
        return String::from("that is not an age");
    };
    format!("next year you will be {}", age + 1)
}

fn main() {
    let config_max = Some(3u8);
    if let Some(max) = config_max {
        println!("The maximum is configured to be {max}");
    }

    let maybe: Option<u8> = None;
    if let Some(v) = maybe {
        println!("got {v}");
    } else {
        println!("nothing there");
    }

    println!("{}", greet("12"));
    println!("{}", greet("twelve"));
    println!("is it Some? {}", matches!(config_max, Some(n) if n > 2));
}
''')

K.code('sizes', r'''
use std::mem::size_of;

enum Light {
    Red,
    Amber,
    Green,
}

fn main() {
    println!("Light: {} byte", size_of::<Light>());
    println!("u32: {}, Option<u32>: {}", size_of::<u32>(), size_of::<Option<u32>>());
    println!("Box<i32>: {}, Option<Box<i32>>: {}", size_of::<Box<i32>>(), size_of::<Option<Box<i32>>>());
    println!("&str: {}, Option<&str>: {}", size_of::<&str>(), size_of::<Option<&str>>());
    println!("Light::Green as a number: {}", Light::Green as u8);
    let _ = (Light::Red, Light::Amber);
}
''')

K.lesson('enum', 'Enums: one of several kinds', f'''
{talk('An enum is a type that can be exactly one of a fixed list of things, called variants. A traffic light is red, amber or green, never two at once. An IP address is either version 4 or version 6. In Rust each variant can also carry its own data, of different shapes. That makes Rust enums far more powerful than the simple numbered lists in C or Java. You can add methods to an enum with impl, just like a struct.')}
{run('ip')}
{table(['Variant', 'Holds', 'Looks like'], [
    ['Quit', 'Nothing', 'A unit struct'],
    ['Move {{ x, y }}', 'Two named numbers', 'A normal struct'],
    ['Write(String)', 'One String', 'A tuple struct'],
    ['ChangeColor(i32, i32, i32)', 'Three numbers', 'A tuple struct'],
])}
<p>All four are the same type, Message, so one function or one Vec can handle any of them. In other languages you might need four classes and an interface to get the same thing.</p>
''', kw=['enum', 'variant', 'IpAddr', 'Message', 'sum type', 'algebraic data type'])

K.lesson('option', 'Option: no more null', f'''
{talk('Many languages have null, a value that means nothing is here. The trouble is that any variable might secretly be null, and using it crashes the program. Tony Hoare, who invented null references in 1965, called it his billion dollar mistake in a 2009 talk. Rust has no null. A value that might be missing has the type Option. It is either Some with a value inside, or None. Because Option of i8 and i8 are different types, you cannot forget to check.')}
{run('option')}
{run('noadd')}
{compiler('error E0277: cannot add Option&lt;i8&gt; to i8. The compiler will not let you use a maybe missing value as if it were there. You must take the value out first, with match, if let, unwrap_or and similar.')}
{wwh('Option&lt;T&gt; is an enum with two variants: Some(T) and None. It is in the prelude, so you write Some and None directly.',
     'So a missing value is visible in the type, and the compiler forces every caller to handle it.',
     'Functions like find, position, get and parse().ok() return Option. You unpack it with match, if let, let else, or helpers like unwrap_or, map and the ? operator.')}
''', kw=['Option', 'Some', 'None', 'null', 'billion dollar mistake', 'E0277'])

K.lesson('match', 'match: the control flow for enums', f'''
{talk('match compares a value against a list of patterns, top to bottom, and runs the code of the first one that fits. Think of a coin sorting machine. The coin rolls down a track and falls into the first hole that fits it. A pattern can also pull data out of a variant, like the state inside a Quarter. And every arm of a match must give back the same type.')}
{run('coin')}
{viz('rsmatch')}
{run('nonexh')}
{compiler('error E0004: non-exhaustive patterns: None not covered. Matches in Rust must cover every possible value. That is how the compiler makes sure you never forget the None case, or a new variant someone adds next year.')}
''', kw=['match', 'pattern', 'arm', 'exhaustive', 'E0004', 'binding'])

K.lesson('patterns', 'More patterns: |, ranges, guards and _', f'''
{talk('Patterns can say more than one exact value. A vertical bar means or. A range like 4 dot dot equals 9 matches everything from 4 to 9. An if after a pattern adds an extra condition, called a match guard. An underscore matches anything and ignores it, which makes a good last arm. A plain name also matches anything but keeps the value in that name.')}
{run('dice')}
{table(['Pattern', 'Matches', 'Example'], [
    ['A value', 'Exactly that value', '<code>6 =&gt;</code>'],
    ['a | b', 'Either one', '<code>2 | 3 =&gt;</code>'],
    ['a..=b', 'Any value from a to b, both included', '<code>4..=5 =&gt;</code>'],
    ['name', 'Anything, and binds it to name', '<code>other =&gt;</code>'],
    ['_', 'Anything, ignored', '<code>_ =&gt;</code>'],
    ['pat if cond', 'pat, but only when cond is true', '<code>x if x % 2 == 0 =&gt;</code>'],
])}
{note('Guards do not count when the compiler checks that a match covers everything, because it cannot know whether a condition will be true. You almost always still need a final _ arm after a guard.', 'warn')}
''', kw=['or pattern', 'range pattern', 'match guard', 'wildcard', '_', 'catch all'])

K.lesson('iflet', 'if let, let else and matches!', f'''
{talk('Sometimes you only care about one pattern. Writing a whole match with an empty underscore arm is noisy, so Rust has if let. It runs the block only when the pattern fits, and you can add an else. let else does the opposite: it unpacks the value or leaves the function early, so the happy path stays flat. The matches macro just answers yes or no: does this value fit this pattern.')}
{run('iflet')}
{versus('Picking the tool', ['Tool', 'Use it when', 'Exhaustive?'], [
    ['match', 'Several cases each need their own code', 'Yes, checked'],
    ['if let ... else', 'One case matters, maybe with a fallback', 'No'],
    ['let ... else', 'You need the value to continue, otherwise leave', 'The else must exit (return, break, panic)'],
    ['matches!', 'You need a bool', 'No'],
], 'let else became stable in Rust 1.65 in November 2022 and is now common in real code.')}
''', kw=['if let', 'let else', 'matches!', 'early return'])

K.lesson('mem', 'How enums sit in memory', f'''
{talk('An enum value stores a small number called the tag that says which variant it is, plus room for the biggest variant’s data. A plain enum like Light needs only one byte. But Rust is clever with Option. A Box or a reference can never be zero, so Rust uses zero to mean None. Then Option of a Box takes no extra space at all. This trick is called the niche optimisation.')}
{run('sizes')}
{mem('Option&lt;u32&gt; needs 8 bytes: 4 for the number and room for a tag, rounded to the alignment of u32. Option&lt;&amp;str&gt; and Option&lt;Box&lt;T&gt;&gt; stay the same size as the pointer, because a null pointer can stand for None. That is why Option is free to use for maybe missing pointers.')}
{ladder(
    '<p>An enum is one of a fixed list of variants. Option says a value may be missing, and the compiler makes you check.</p>',
    '<p>Variants carry data of any shape. match covers every case, top to bottom. if let and let else handle one case. Patterns support |, ranges, guards, bindings and _.</p>',
    '<p>Rust enums are sum types, structs are product types. Together they let you make illegal states unrepresentable. Niche optimisation makes Option of a pointer free.</p>',
    '<p>The compiler checks exhaustiveness and finds unreachable arms using pattern usefulness analysis. #[non_exhaustive] on a public enum forces users to keep a _ arm so you can add variants later without breaking them.</p>')}
''', kw=['enum size', 'tag', 'discriminant', 'niche optimisation', 'size_of'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>enum</b> lists variants. Each can hold no data, a tuple or named fields. impl adds methods.',
    '<b>Option&lt;T&gt;</b> is Some(value) or None. Rust has no null, so the type tells you when to check.',
    '<b>match</b> must cover every value (E0004). The first matching arm wins. Patterns can bind data.',
    '<b>Patterns</b>: |, a..=b, names, _, and guards with if. Guards do not count for exhaustiveness.',
    '<b>if let</b>, <b>let else</b> and <b>matches!</b> handle a single pattern neatly.'],
    'Ownership and data 1.5: collections, Vec, String and HashMap.')}
{files('Three tasks: a traffic light that knows its next colour, a safe division with Option, and a shape area with match.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'How many variants can an enum value be at one time?', ['None', 'Exactly one', 'Two', 'All of them'], 1, 'One of several.', 'That is the point of an enum.')
K.quiz('e', 'What are the two variants of Option&lt;T&gt;?', ['Ok and Err', 'Some and None', 'True and False', 'Null and Value'], 1, 'In the prelude.', 'Result has Ok and Err.')
K.quiz('e', 'What does _ mean in a match arm?', ['Zero', 'Match anything and ignore it', 'An error', 'The last value'], 1, 'Wildcard.', 'Good as the final arm.')
K.quiz('m', 'What does <code>4..=9</code> match?', ['4 to 8', '4 to 9, both included', 'Only 4 and 9', '5 to 9'], 1, 'Inclusive range.', '..= includes the end.')
K.quiz('m', 'Why does <code>x + y</code> fail with x: i8 and y: Option&lt;i8&gt;?', ['Overflow', 'They are different types, so you must unpack the Option first', 'Missing mut', 'Option is unsafe'], 1, 'E0277.', 'Use match or unwrap_or.')
K.quiz('m', 'What error do you get if a match misses None?', ['E0308', 'E0004 non-exhaustive patterns', 'E0382', 'It compiles'], 1, 'Exhaustive.', 'Every case must be handled.')
K.quiz('m', 'Which runs a block only when one pattern matches?', ['while', 'if let', 'loop', 'impl'], 1, 'Shorter than match.', 'An else is optional.')
K.quiz('h', 'In <code>let Some(x) = opt else { ... };</code>, what must the else block do?', ['Return a default value', 'Diverge: return, break, continue or panic', 'Nothing', 'Assign x'], 1, 'It cannot fall through.', 'Its type is the never type !.')
K.quiz('h', 'Do arms with guards count toward exhaustiveness?', ['Yes', 'No', 'Only with ranges', 'Only in release'], 1, 'The compiler cannot know the condition.', 'Add a _ arm.')
K.quiz('h', 'Why is Option&lt;Box&lt;i32&gt;&gt; the same size as Box&lt;i32&gt;?', ['Box is small', 'A Box is never null, so null can mean None (niche optimisation)', 'Option is free always', 'It is not'], 1, 'Niche.', 'Option&lt;u32&gt; does grow.')
K.quiz('x', 'What does #[non_exhaustive] on a library enum force on users outside the crate?', ['Nothing', 'Their matches must include a wildcard arm, so new variants can be added later', 'They cannot match on it', 'They must use if let'], 1, 'Future proofing.', 'std::io::ErrorKind uses it.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'value_in_cents is called for a Penny, a Dime and a Quarter. What is the total?', '36', 'Add the arms.', ['1 + 10 + 25.', 'Each match gives one value.', eq('36 cents')], check=36)
K.calc('e', 'plus_one(Some(5)) gives Some of what number?', '6', 'Add one inside.', ['Some(i) binds i = 5.', 'Some(i + 1).', eq('Some(6)')], check=6)
K.calc('m', 'How many u8 values does the pattern <code>4..=9</code> match?', '6', 'Both ends included.', ['4, 5, 6, 7, 8, 9.', '9 minus 4 plus 1.', eq('6 values')], check=6)
K.calc('m', 'A match on a u8 has arms 0..=99 and 100..=199 only. How many values are not covered?', '56', 'u8 goes to 255.', ['Covered: 0 to 199, that is 200 values.', '256 minus 200.', eq('56 values (200 to 255)')], check=56)
K.calc('h', 'What is size_of::&lt;Option&lt;u32&gt;&gt;() in bytes?', '8', 'Tag plus value, aligned to 4.', ['u32 is 4 bytes and has no niche.', 'A tag needs room and alignment rounds up to 8.', eq('8 bytes')], check=8)
K.calc('h', 'What is size_of::&lt;Option&lt;&amp;str&gt;&gt;() on 64 bit?', '16', 'Niche in the pointer.', ['&amp;str is 16 bytes: pointer and length.', 'A null pointer means None, no extra tag.', eq('16 bytes')], check=16)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('light', 'e', 'Traffic light',
         '<p>Write the method <code>next(&amp;self) -&gt; Light</code>: Red goes to Green, Green to Amber, Amber to Red. Also write <code>seconds(&amp;self) -&gt; u32</code>: Red 30, Amber 3, Green 25.</p>',
         '''
#[derive(Debug, PartialEq)]
enum Light {
    Red,
    Amber,
    Green,
}

impl Light {
    fn next(&self) -> Light {
        todo!()
    }
    fn seconds(&self) -> u32 {
        todo!()
    }
}
''', [('Light::Red.next()', 'Light::Green'), ('Light::Amber.next()', 'Light::Red'), ('Light::Green.seconds()', '25'), ('Light::Amber.seconds()', '3')],
         '''
#[derive(Debug, PartialEq)]
enum Light {
    Red,
    Amber,
    Green,
}

impl Light {
    fn next(&self) -> Light {
        match self {
            Light::Red => Light::Green,
            Light::Green => Light::Amber,
            Light::Amber => Light::Red,
        }
    }
    fn seconds(&self) -> u32 {
        match self {
            Light::Red => 30,
            Light::Amber => 3,
            Light::Green => 25,
        }
    }
}
''', 'One match on self, one arm per colour.', '<p>No _ arm is needed because all three variants are listed. Add a fourth colour and the compiler will point at both methods.</p>')
K.assign('div', 'm', 'Safe division',
         '<p>Write <code>safe_div(a: i32, b: i32) -&gt; Option&lt;i32&gt;</code> that returns None when b is 0, otherwise Some(a / b).</p>',
         '''
fn safe_div(a: i32, b: i32) -> Option<i32> {
    todo!()
}
''', [('safe_div(10, 2)', 'Some(5)'), ('safe_div(7, 0)', 'None'), ('safe_div(-9, 3)', 'Some(-3)')],
         '''
fn safe_div(a: i32, b: i32) -> Option<i32> {
    if b == 0 {
        None
    } else {
        Some(a / b)
    }
}
''', 'Check b first.', '<p>The standard library has the same idea built in: <code>a.checked_div(b)</code>.</p>')
K.assign('shape', 'h', 'Area of any shape',
         '<p>Write <code>area(s: &amp;Shape) -&gt; f64</code>. Circle { r } is 3.14 × r × r, Rect(w, h) is w × h, and Square(side) is side × side. Use 3.14, not PI, so the tests stay simple.</p>',
         '''
#[derive(Debug)]
enum Shape {
    Circle { r: f64 },
    Rect(f64, f64),
    Square(f64),
}

fn area(s: &Shape) -> f64 {
    todo!()
}
''', [('area(&Shape::Circle { r: 1.0 })', '3.14'), ('area(&Shape::Rect(2.0, 3.0))', '6.0'), ('area(&Shape::Square(4.0))', '16.0')],
         '''
#[derive(Debug)]
enum Shape {
    Circle { r: f64 },
    Rect(f64, f64),
    Square(f64),
}

fn area(s: &Shape) -> f64 {
    match s {
        Shape::Circle { r } => 3.14 * r * r,
        Shape::Rect(w, h) => w * h,
        Shape::Square(side) => side * side,
    }
}
''', 'Bind the data in each arm: <code>Shape::Rect(w, h) =&gt; w * h</code>.', '<p>Matching on a reference gives references inside the arms. Arithmetic on &amp;f64 works directly.</p>')

K.must('enum', 'A type with a fixed list of variants. Each variant can carry its own data. impl adds methods.')
K.must('Option', 'Some(T) or None. Rust has no null. Unpack with match, if let, let else, unwrap_or or ?.')
K.must('match', 'Arms tried top to bottom, first match wins, must be exhaustive (E0004). Arms bind data.')
K.must('Patterns', 'Values, a | b, ranges a..=b, names, _ and guards. Guards do not count for exhaustiveness.')
K.must('Niche', 'Option of a Box or reference is the same size as the pointer itself.')

T = K.topic(
    slug='rs-enums', topic='rs-enums', step=(2, 'Data types of your own', 'rs-o2', 'Structs, enums and pattern matching to model real data.', 'Beginner'),
    title='Enums, Option and match', short='Enums and match', badge='1.4', minutes=55,
    lead='Enums whose variants carry data, Option in place of null, match with exhaustive checking, patterns with ranges and guards, if let, let else and how enums are stored.',
    desc='Rust enum, variants with data, Option Some None, no null, billion dollar mistake, match, exhaustive E0004, patterns, or pattern, range pattern, match guard, wildcard, if let, let else, matches!, niche optimisation, enum size',
    summary='Enums, Option, match, patterns, if let and let else.',
    keywords=['enum', 'Option', 'match', 'pattern', 'if let', 'let else'],
    recap='<p>An enum is one of a fixed list of variants that can hold data. Option replaces null, and match makes you handle every case.</p>',
    added='2026-12-03')
