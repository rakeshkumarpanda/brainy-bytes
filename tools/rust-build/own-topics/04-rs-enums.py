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
<h3>The form with &ldquo;please tick one&rdquo;</h3>
<p>On a form it says: &ldquo;I am paying by: cash, card, bank transfer&rdquo;. You tick one of them. Behind card there is a field for the number, behind bank transfer one for the account. Behind cash there is nothing, because nothing is needed.</p>
<p>Two things are special about it. There can only ever be one tick. And depending on which one it is, different details belong to it. Nobody has to write a card number if they are paying cash.</p>
<p>With a struct you cannot say this well. A struct is &ldquo;this and this and this&rdquo;. You would need boxes for all the details, and most of them would be empty. What is needed here is &ldquo;this or this or this&rdquo;. In Rust it is called an enum, short for enumeration, listing.</p>
{run('ip')}
<h3>Reading the output</h3>
<p>An internet address comes in two forms. The old one has four numbers, <code>V4(127, 0, 0, 1)</code>. The new one is longer and is kept as text here, <code>V6("::1")</code>. Both are an <code>IpAddr</code>, and a function that takes an address does not have to care which of the two it is at first.</p>
<p><code>Message</code> goes further. It has four forms, and each one looks different: one with nothing, one with two named numbers, one with a text, one with three numbers. In the list <code>msgs</code> they all lie next to each other, and <code>describe</code> goes through them and says something suitable about each one.</p>
{table(['Variant', 'Holds', 'Looks like'], [
    ['Quit', 'Nothing', 'A unit struct'],
    ['Move {{ x, y }}', 'Two named numbers', 'A normal struct'],
    ['Write(String)', 'One String', 'A tuple struct'],
    ['ChangeColor(i32, i32, i32)', 'Three numbers', 'A tuple struct'],
])}
<h3>The impossible can no longer be written down</h3>
<p>This is the actual point of enums. Imagine an order as a struct: <code>paid: bool</code>, <code>paid_on: date or empty</code>, <code>cancelled: bool</code>, <code>shipped: bool</code>. With three yes or no boxes there are eight combinations. Shipped and cancelled at the same time. Paid, but without a date. At least half of it is nonsense, and sometime a program will get into precisely such a state, and somebody spends a day finding out how.</p>
<p>As an enum it says: an order is <code>Open</code>, or <code>Paid(date)</code>, or <code>Shipped(date, parcel number)</code>, or <code>Cancelled(reason)</code>. The nonsense has no form any more. You cannot even write it down. In English there is a phrase for it that you will read often: make illegal states unrepresentable.</p>
<h3>Counting possibilities</h3>
<p>There is a small calculation that helps you to choose between struct and enum. With a struct the possibilities are multiplied. Two boxes with yes or no give 2 times 2, so 4 states, and with five of them there are already 32. With an enum they are added up. Three forms without content are 3 states.</p>
<p>Now compare with reality. How many states can your order really have. If you come to five and your struct allows 32, then there are 27 states that must not exist, and for each one somebody has to pay attention somewhere. The nearer the two numbers are to each other, the less can go wrong.</p>
''', kw=['enum', 'variant', 'IpAddr', 'Message', 'sum type', 'algebraic data type'])

K.lesson('option', 'Option: no more null', f'''
<h3>The row of post boxes</h3>
<p>In a block of flats you open your post box in the morning. Either there is something in it, or there is not. Both are completely normal. You would never reach in without looking and carry away an imaginary letter.</p>
<p>A value that may be missing is such a box. In Rust it is an enum with two forms, and it is so important that it is available everywhere: <code>Option</code>, either <code>Some(value)</code> or <code>None</code>.</p>
{run('option')}
<h3>Three answers</h3>
<p><code>plus_one</code> adds one, if there is something. From <code>Some(5)</code> comes <code>Some(6)</code>. From <code>None</code> comes <code>None</code>. An empty box stays an empty box, no matter how much you add to it.</p>
<p>Then somebody is looked for in a list. <code>position</code> gives back at which place they are standing. Ravi stands at place 1, counted from zero. Meera is not there, so <code>None</code>. Think about what other languages do here: many give back minus 1. That is a number, and with a number you can go on calculating. Somebody takes place minus 1 of the list, and in Python that is even allowed and gives you the last one.</p>
<p>In the last line <code>unwrap_or(0)</code> stands. This means: open the box, and if there is nothing in it, take 0.</p>
{run('noadd')}
{compiler('error E0277: cannot add Option&lt;i8&gt; to i8. The compiler will not let you use a maybe missing value as if it were there. You must take the value out first, with match, if let, unwrap_or and similar.')}
{wwh('Option&lt;T&gt; is an enum with two variants: Some(T) and None. It is in the prelude, so you write Some and None directly.',
     'So a missing value is visible in the type, and the compiler forces every caller to handle it.',
     'Functions like find, position, get and parse().ok() return Option. You unpack it with match, if let, let else, or helpers like unwrap_or, map and the ? operator.')}
<h3>Why the refusal is a favour</h3>
<p><code>x</code> is a number. <code>y</code> is a box in which there may be a number. Adding the two makes no sense, like &ldquo;five plus letter box&rdquo;. The compiler says exactly that and lists what it could add instead.</p>
<p>In daily work this means: if it says <code>i8</code> somewhere, then it is there, definitely, without a check. If it says <code>Option&lt;i8&gt;</code>, you have to look. You no longer have to guess where you should be careful. In languages with null every single value is a possible empty box, and since nobody checks everywhere, people check in the places where it has crashed before.</p>
<h3>Working with the box while it stays closed</h3>
<p>You will often have to do several things in a row, and each may come out empty. An example: from a list of customers find the one with the number 7, take their email address, which not everyone has entered, and from this take the part after the @ sign.</p>
<p>Written with a <code>match</code> for each step, this becomes a staircase with three levels. But the box can do it for you. <code>find_customer(7).and_then(|c| c.email).map(|e| e.len())</code> reads from left to right: find the customer, then take the address if there is one, then work out its length. If somewhere on the way there is nothing, then every further step is skipped, and at the end you hold a <code>None</code>.</p>
<p><code>map</code> is for steps that always work. <code>and_then</code> is for steps that may come out empty themselves. If you confuse the two, you get a box inside a box, <code>Option&lt;Option&lt;...&gt;&gt;</code>, and that is the sign that you wanted the other one. The strange notation with the vertical lines is a small function without a name, and it gets its own chapter in the next section.</p>
<h3>Zero, empty and missing</h3>
<p>These are three different things, and mixing them up is expensive. A balance of 0 means that the account is empty. An empty text means that somebody deliberately left a field empty. <code>None</code> means that we do not know. If a weather station is broken, then the temperature is not 0 degrees. A program that stores 0 there draws a wonderful dip into the curve, and at the end of the month the average is wrong.</p>
<p>With 30 days, 29 of them at 20 degrees and one broken with a 0 entered, the average is 580 divided by 30, so 19.3 instead of 20. Nobody will notice it. And that is the bad thing about it. With <code>Option&lt;f64&gt;</code> you have to decide at the latest when adding up what is to happen with the missing day.</p>
''', kw=['Option', 'Some', 'None', 'null', 'billion dollar mistake', 'E0277'])

K.lesson('match', 'match: the control flow for enums', f'''
<h3>The sorting office</h3>
<p>In a sorting office parcels come along a belt, and depending on the label each goes to a different place. A letter to the left. A parcel to the right. With a parcel from abroad somebody opens the attached envelope and takes out the customs form, since it is needed for the next step.</p>
<p><code>match</code> does both. It sorts by form, and it takes out what is inside.</p>
{run('coin')}
<h3>Counting the coins</h3>
<p>The penny gives 1 cent and prints a line. The dime gives 10. With the quarter something is taken out: <code>Coin::Quarter(state)</code> puts the state in the name <code>state</code>, and with that the line &ldquo;State quarter from Alaska!&rdquo; can be printed. 1 plus 10 plus 25 makes 36.</p>
<p>An American 25 cent coin really does have a different back for each state. The example comes from the official Rust book, and it shows nicely why only this one form carries something additional. The other coins look the same everywhere.</p>
{viz('rsmatch')}
<h3>Trying the arms one after the other</h3>
<p>In the animation there is a number and a list of arms. First the compiler looks at whether everything is covered, before anything runs at all. Then the 7 goes down: not 0, not 1, 2 or 3, but between 4 and 9. Match. The rest is not looked at any more.</p>
<p>Set n to 42 and see how the number falls through three arms until the fourth one takes it. Then use the tip in which the <code>_</code> arm is missing. Now it already ends at the first step: for odd numbers above 9 there is no place. The compiler does not wait until such a number comes along.</p>
<p>One more experiment: put <code>_ =&gt; "something else"</code> right at the front. From then on every number lands there, because the first one that fits wins. Order matters.</p>
{run('nonexh')}
{compiler('error E0004: non-exhaustive patterns: None not covered. Matches in Rust must cover every possible value. That is how the compiler makes sure you never forget the None case, or a new variant someone adds next year.')}
<h3>A new case in a year&rsquo;s time</h3>
<p>Here somebody forgot <code>None</code>. In such a small function you see it with the naked eye. The real value shows later.</p>
<p>Suppose your shop has the three forms of payment from the beginning, and 14 places in the program treat them. In a year a fourth is added. You enter it in the enum and build. The compiler reports 14 mistakes, each with a line number. You work through them, and when it is quiet, you are finished. This is an almost pleasant way of working. You change one thing, and somebody hands you the complete list of consequences.</p>
''', kw=['match', 'pattern', 'arm', 'exhaustive', 'E0004', 'binding'])

K.lesson('patterns', 'More patterns: |, ranges, guards and _', f'''
<h3>The recipe for sorting washing</h3>
<p>Washing is not sorted by single pieces. Nobody says: this shirt here, that sock there. People say: everything white. Everything up to 40 degrees. Everything made of wool, except if it says &ldquo;machine wash&rdquo; on it. The rest.</p>
<p>Patterns in a <code>match</code> can say the same things: one value, several, an area, a condition and the rest.</p>
{run('dice')}
<h3>Which pattern took which number</h3>
<p>1 is a single value. 3 falls into <code>2 | 3</code>, &ldquo;two or three&rdquo;. 5 lies in the area <code>4..=5</code>. 6 has an arm of its own. 9 does not exist on a die and ends up with <code>_</code>.</p>
<p>Below that is a guard: <code>x if x % 2 == 0</code>. It takes every number at first, gives it the name x, and asks whether it can be divided by two without a remainder. 42 can.</p>
{table(['Pattern', 'Matches', 'Example'], [
    ['A value', 'Exactly that value', '<code>6 =&gt;</code>'],
    ['a | b', 'Either one', '<code>2 | 3 =&gt;</code>'],
    ['a..=b', 'Any value from a to b, both included', '<code>4..=5 =&gt;</code>'],
    ['name', 'Anything, and binds it to name', '<code>other =&gt;</code>'],
    ['_', 'Anything, ignored', '<code>_ =&gt;</code>'],
    ['pat if cond', 'pat, but only when cond is true', '<code>x if x % 2 == 0 =&gt;</code>'],
])}
{note('Guards do not count when the compiler checks that a match covers everything, because it cannot know whether a condition will be true. You almost always still need a final _ arm after a guard.', 'warn')}
<h3>Two ways of saying &ldquo;the rest&rdquo;</h3>
<p><code>other</code> and <code>_</code> both take everything. The difference: with <code>other</code> you have the value in your hand and can use it, for example for a message &ldquo;do not know what to do with 9&rdquo;. With <code>_</code> you say that you do not care.</p>
<p>It is worth being sparing with both. If you have an enum with five forms and write three of them out and then <code>_</code>, then the compiler is satisfied for all time. If a sixth one comes, it silently goes to the rest. So with your own enums write out all the forms if possible, even if two of them do the same.</p>
''', kw=['or pattern', 'range pattern', 'match guard', 'wildcard', '_', 'catch all'])

K.lesson('iflet', 'if let, let else and matches!', f'''
<h3>Only one case interests me</h3>
<p>Sometimes you want to know only one thing. Is there a letter from the landlord in the box, yes or no. If there are three other forms of post, they do not matter now.</p>
<p>You can do that with <code>match</code> and a <code>_</code> that does nothing. But it reads like a form in which four of five fields are crossed out. For this there are shorter forms.</p>
{run('iflet')}
<h3>Four tools in one program</h3>
<p><code>if let Some(max) = config_max</code> asks: is there something in the box, and if so, name it max. There is a 3 in it, and this gives the first line.</p>
<p>The second has an <code>else</code>. The box is empty, so &ldquo;nothing there&rdquo;.</p>
<p><code>greet</code> uses <code>let else</code>. With &ldquo;12&rdquo; the age is unpacked, and it goes on straight ahead: 13 next year. With &ldquo;twelve&rdquo; the function leaves early with a sentence. You saw this form in the chapter on loops and conditions, the ticket inspection at the entrance.</p>
<p><code>matches!</code> only gives a yes or a no. Is there something in the box that is greater than 2. This is practical for filtering a list.</p>
{versus('Picking the tool', ['Tool', 'Use it when', 'Exhaustive?'], [
    ['match', 'Several cases each need their own code', 'Yes, checked'],
    ['if let ... else', 'One case matters, maybe with a fallback', 'No'],
    ['let ... else', 'You need the value to continue, otherwise leave', 'The else must exit (return, break, panic)'],
    ['matches!', 'You need a bool', 'No'],
], 'let else became stable in Rust 1.65 in November 2022 and is now common in real code.')}
<h3>How to choose</h3>
<p>Begin with the question of how many cases interest you. With two or more take <code>match</code>. With one take <code>if let</code>. If you cannot go on at all without the value, take <code>let else</code>. If you only want to know whether it is so, take <code>matches!</code>.</p>
<p>And there is a fifth way that you will use more and more: the box has functions of its own. <code>unwrap_or(0)</code> you have seen. <code>map</code> changes the content, if there is some. <code>and_then</code> does something with it that can itself fail. With these you can write a whole chain without a single <code>if</code>.</p>
''', kw=['if let', 'let else', 'matches!', 'early return'])

K.lesson('mem', 'How enums sit in memory', f'''
<h3>The box with the label on it</h3>
<p>An enum has to remember which form it has at the moment. So there is a small number at the front, the tag, and behind it enough space for the largest of the forms. It is like a tool case that is made for the largest drill. If there is only a small one in it, the case is still the same size.</p>
{run('sizes')}
<h3>The free Option</h3>
<p><code>Light</code> has three forms without content. A byte is enough. <code>Option&lt;u32&gt;</code> needs 8: 4 for the number, and the tag takes another 4, because of the straight addresses from the last chapter.</p>
<p>And now look at the third line. <code>Box&lt;i32&gt;</code> is 8 bytes, and <code>Option&lt;Box&lt;i32&gt;&gt;</code> is 8 too. Where does it say whether there is something in it. The answer is clever. A <code>Box</code> contains an address, and an address is never zero. So the compiler uses the zero as a sign for <code>None</code>. The same goes for <code>&amp;str</code> in the line below.</p>
<p>So Rust has in memory exactly what C has, an address or a zero. The difference exists only while building, where you cannot forget to look. This is the safety for which you pay nothing.</p>
{mem('Option&lt;u32&gt; needs 8 bytes: 4 for the number and room for a tag, rounded to the alignment of u32. Option&lt;&amp;str&gt; and Option&lt;Box&lt;T&gt;&gt; stay the same size as the pointer, because a null pointer can stand for None. That is why Option is free to use for maybe missing pointers.')}
<h3>Watch out for one large form</h3>
<p>Since every value is as large as the largest form, one single large one can spoil everything. If an enum has nine forms with 16 bytes and one with 2,000, every value takes up over 2,000 bytes. In a list with 100,000 entries that is 200 megabytes, even if the large one never occurs. In such a case put the large content in a <code>Box</code>. Then there is only an address in the case, and the total comes down to a few megabytes. The tool <code>cargo clippy</code> warns you about it.</p>
<h3>A second example: the lost property office in Porto</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Inês works in the lost property office of a tram company in Porto. For each object there is an entry in a program, and it had four fields: found on, collected on, given to charity on, name of the owner. All of them could be empty.</p>
<p>One afternoon there is an umbrella in the list that has been collected and given to charity as well. For a rucksack a name is entered, but no date of collection. Has it been collected, or did somebody only ring up. Nobody can say. In the statistics at the end of the year there are 40 objects more going out than came in.</p>
<p>Inês draws arrows on a sheet. An object is found. Then it lies there. Perhaps somebody gets in touch, then it is reserved, and that needs a name and a telephone number. Then it is collected, with a date and a signature. Or 90 days go by, and it goes to charity, with a date and the name of the organisation.</p>
<p>There are four states, and each has its own details. This becomes <code>Stored {{ since }}</code>, <code>Reserved {{ name, phone }}</code>, <code>Collected {{ on, signature }}</code> and <code>Donated {{ on, to }}</code>. The umbrella that is both can no longer be entered. If it is reserved, there has to be a telephone number.</p>
<p>In summer a fifth comes: wallets have to go to the police. Inês&rsquo;s colleague adds <code>HandedToPolice {{ on, file_number }}</code> and gets a list with six places from the compiler. One of them is the annual statistics. Nobody would have thought of that one.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>An enum is one of a fixed list of variants. Option says a value may be missing, and the compiler makes you check.</p>',
    '<p>Variants carry data of any shape. match covers every case, top to bottom. if let and let else handle one case. Patterns support |, ranges, guards, bindings and _.</p>',
    '<p>Rust enums are sum types, structs are product types. Together they let you make illegal states unrepresentable. Niche optimisation makes Option of a pointer free.</p>',
    '<p>The compiler checks exhaustiveness and finds unreachable arms using pattern usefulness analysis. #[non_exhaustive] on a public enum forces users to keep a _ arm so you can add variants later without breaking them.</p>')}
<h3>A wrong belief: unwrap is how you get at the value</h3>
<p>In many examples on the internet it says <code>.unwrap()</code>. It opens the box and takes out what is inside. If there is nothing in it, the program stops. In a short example that is fine, since it saves space. In a real program it is a place where you are saying: I am so sure that I will let everything crash if I am wrong.</p>
<p>Sometimes you really are that sure. Then write <code>expect("the list was checked for being empty above")</code> so that the next person knows why. In all other cases there is a form in this chapter that is just as short and does not crash. And if you want to pass on the missing value to whoever called you, the next but one chapter has a single character for it, the question mark.</p>
''', kw=['enum size', 'tag', 'discriminant', 'niche optimisation', 'size_of'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: think of a thing in your surroundings that goes through several states, such as a parcel, a washing machine or a job application. Draw the states and write under each one which details belong only to it. This drawing is already an enum. All that is missing is the word at the front.</p>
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
