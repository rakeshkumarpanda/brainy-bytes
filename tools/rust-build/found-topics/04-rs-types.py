# Foundations 2.2: data types. Follows The Rust Programming Language chapter 3.2 (scalar types: integers i8 to i128,
# u8 to u128, isize and usize, literals 98_222, 0xff, 0o77, 0b1111_0000, b'A', integer overflow panics in debug and
# wraps in release, checked_, wrapping_, overflowing_ and saturating_ methods, f32 and f64 with f64 the default, bool,
# char as a 4 byte Unicode scalar value, tuples and arrays with index out of bounds panics) and the Rust Reference on
# numeric casts with as (truncation and saturating float to int since Rust 1.45). Every number on this page comes from a
# real run with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-types')
K = RKit()

K.code('ints', r'''
fn main() {
    let age: u8 = 12;              // 0 to 255
    let temperature: i32 = -7;     // the default integer
    let population: u64 = 1_428_627_663;
    let big: i128 = 170_141_183_460_469_231_731_687_303_715_884_105_727;
    println!("{age} {temperature} {population}");
    println!("i128 max = {big}");
    println!("u8 range: {} to {}", u8::MIN, u8::MAX);
    println!("i8 range: {} to {}", i8::MIN, i8::MAX);
    println!("hex {} octal {} binary {} byte {}", 0xff, 0o77, 0b1111_0000, b'A');
}
''')

K.code('overflow', r'''
fn main() {
    let level: u8 = 250;
    println!("checked:    {:?}", level.checked_add(10));
    println!("wrapping:   {}", level.wrapping_add(10));
    println!("saturating: {}", level.saturating_add(10));
    println!("overflowing:{:?}", level.overflowing_add(10));
    println!("fits:       {:?}", level.checked_add(5));
}
''')

K.code('boom', r'''
fn add_bonus(score: u8, bonus: u8) -> u8 {
    score + bonus
}

fn main() {
    println!("{}", add_bonus(200, 50));
    println!("{}", add_bonus(250, 10));   // 260 does not fit in a u8
}
''', panic=True)

K.code('floats', r'''
fn main() {
    let price = 19.99;            // f64 by default
    let small: f32 = 0.1;
    println!("{price} {small}");
    println!("0.1 + 0.2 = {}", 0.1 + 0.2);
    println!("equal to 0.3? {}", 0.1 + 0.2 == 0.3);
    println!("close to 0.3? {}", (0.1_f64 + 0.2 - 0.3).abs() < 1e-9);
    println!("7 / 2 = {} but 7.0 / 2.0 = {}", 7 / 2, 7.0 / 2.0);
    println!("-7 / 2 = {} and -7 % 2 = {}", -7 / 2, -7 % 2);
    println!("1.0 / 0.0 = {}", 1.0_f64 / 0.0);
    println!("square root of 2 = {:.4}", 2.0_f64.sqrt());
}
''')

K.code('chars', r'''
fn main() {
    let letter = 'z';
    let heart = '♥';
    let crab = '🦀';
    let is_rust_fun: bool = true;
    println!("{letter} {heart} {crab} {is_rust_fun}");
    println!("a char is {} bytes", std::mem::size_of::<char>());
    println!("crab as a number: {}", crab as u32);
    println!("'A' + 2 = {}", (b'A' + 2) as char);
    println!("is 7 a digit? {}", '7'.is_ascii_digit());
}
''')

K.code('compound', r'''
fn main() {
    let student: (&str, u32, f64) = ("Asha", 14, 91.5);
    let (name, age, marks) = student;          // unpack
    println!("{name} is {age} and scored {marks}");
    println!("first item with .0: {}", student.0);

    let days = ["Mon", "Tue", "Wed", "Thu", "Fri"];
    let zeros = [0; 4];                        // [0, 0, 0, 0]
    println!("{} days, the third is {}", days.len(), days[2]);
    println!("{zeros:?}");
    let unit = ();                             // the empty tuple, called unit
    println!("unit looks like {unit:?}");
}
''')

K.code('cast', r'''
fn main() {
    let big: i32 = 300;
    let small = big as u8;           // keeps only the low 8 bits: 300 - 256
    println!("300 as u8 = {small}");
    let f = 9.99_f64;
    println!("9.99 as i32 = {}", f as i32);       // drops the fraction
    println!("-1 as u8 = {}", -1_i32 as u8);
    println!("1e10 as u8 = {}", 1e10_f64 as u8);  // floats saturate
    let safe: Result<u8, _> = u8::try_from(big);
    println!("u8::try_from(300) = {safe:?}");
    let ok = u8::try_from(200_i32).unwrap();
    println!("u8::try_from(200) = {ok}");
}
''')

K.lesson('scalar', 'Every value has a type', f'''
<h3>The drawer with the compartments</h3>
<p>In a kitchen drawer there is an insert with compartments. Forks go here, knives there, and the small one at the front is for teaspoons. A soup ladle does not fit in there, and nobody tries to eat soup with a fork. The compartment says two things at the same time: how much space there is, and what you can do with the thing inside.</p>
<p>In a program each value lies in such a compartment, and the kind of compartment is called a type. A type fixes how many bytes the value takes up and which actions are possible. You can add two numbers together. You cannot add a number to a yes.</p>
{wwh('A type says what kind of value something is: a whole number, a decimal, true or false, a letter, or a group of values.',
     'Knowing every type at compile time lets the compiler catch mistakes early and pick the exact amount of memory.',
     'You write the type after a colon, like <code>let age: u8 = 12;</code>, or let the compiler infer it.')}
<h3>Known before the meal</h3>
<p>In some languages the program only looks into the compartment when it needs something. If there is a knife in there instead of a fork, it finds out in the middle of the meal. In Rust the whole drawer is checked before the first guest arrives. This is called statically typed: the type of each value is fixed when the program is built.</p>
<p>You have already seen that you rarely have to write it down. The compiler works it out by itself. But it is always there, and it never changes for as long as the value lives.</p>
{table(['Group', 'Types', 'Example'], [
    ['Signed integers', '<code>i8 i16 i32 i64 i128 isize</code>', '<code>-7</code>'],
    ['Unsigned integers', '<code>u8 u16 u32 u64 u128 usize</code>', '<code>255</code>'],
    ['Floating point', '<code>f32 f64</code>', '<code>3.14</code>'],
    ['Boolean', '<code>bool</code>', '<code>true</code>, <code>false</code>'],
    ['Character', '<code>char</code>', "<code>'z'</code>, <code>'🦀'</code>"],
    ['Tuple', '<code>(i32, f64, &amp;str)</code>', '<code>(1, 2.5, "hi")</code>'],
    ['Array', '<code>[i32; 5]</code>', '<code>[1, 2, 3, 4, 5]</code>'],
])}
<h3>Reading the table</h3>
<p>The first four groups are single things: whole numbers with a sign, whole numbers without one, numbers with a decimal point, yes or no, and single characters. These are called scalar types. The last two put several things together, and you will get to them at the end of this chapter.</p>
<p>The names look like abbreviations from a catalogue, but they follow a simple pattern. A letter says what it is: <code>i</code> for a whole number with a sign (integer), <code>u</code> for one without (unsigned), <code>f</code> for a floating point. The number after it says how many bits there are, that is, how many places for zeros and ones. If you know this, you can read all fourteen names without learning them by heart.</p>
''', kw=['types', 'scalar', 'static typing', 'compound'])

K.lesson('ints', 'Integers', f'''
<h3>The odometer with three wheels</h3>
<p>Old bicycles sometimes have a small counter on the front wheel, with little number wheels. With three wheels it can show from 000 to 999. That is a thousand different states. If you need more, you need more wheels.</p>
<p>In a computer the wheels only have two positions, 0 and 1. With 8 of them there are 2 to the power of 8 states, that is 256. If you begin at 0, the highest number is therefore 255 and not 256, because the zero also needs a place. This is <code>u8</code>.</p>
<p><code>i8</code> has the same 256 states but divides them up differently: half for negative numbers, half for zero and the positive ones. This gives minus 128 to plus 127. The positive side has one less because the zero sits on that side.</p>
{run('ints')}
<h3>Going through the numbers</h3>
<p>The age is a <code>u8</code>, since nobody will be 256 years old. The temperature is an <code>i32</code>, because it can be below zero. For the population of India <code>u64</code> was taken here, and in the source text it is written as <code>1_428_627_663</code>. The underscores are there only for your eyes. The compiler throws them away, and in the output they are gone.</p>
<p>The second line shows the largest number that fits in an <code>i128</code>. It has 39 digits. There is no everyday thing for which you need this many, but for encryption it is quite usual.</p>
<p>The last line shows four ways of writing a number. <code>0xff</code> is counting with 16 digits and gives 255. <code>0o77</code> is counting with 8 digits: 7 times 8 plus 7 is 63. <code>0b1111_0000</code> is the wheels directly, and 128 plus 64 plus 32 plus 16 is 240. And <code>b'A'</code> is the number under which the letter A is stored, 65.</p>
{table(['Type', 'Bits', 'Smallest', 'Largest', 'Typical use'], [
    ['<code>u8</code>', '8', '0', '255', 'Bytes, colour channels, ages'],
    ['<code>i32</code>', '32', '-2,147,483,648', '2,147,483,647', 'The default whole number'],
    ['<code>u32</code>', '32', '0', '4,294,967,295', 'Counts, IDs'],
    ['<code>i64</code>', '64', 'about -9.2 &times; 10<sup>18</sup>', 'about 9.2 &times; 10<sup>18</sup>', 'Money in paise or cents, timestamps'],
    ['<code>u128</code>', '128', '0', 'about 3.4 &times; 10<sup>38</sup>', 'Very big IDs, cryptography'],
    ['<code>usize</code>', '64 on a 64 bit computer', '0', 'about 1.8 &times; 10<sup>19</sup>', 'Lengths and indexes'],
])}
<h3>Which one should you take</h3>
<p>If you are not sure, take <code>i32</code>. The compiler does this too if you say nothing. It reaches up to a bit more than two billion, and the computer handles it at full speed.</p>
<p>There are two exceptions you will meet right away. For lengths and positions in a list Rust always wants <code>usize</code>. This is as wide as an address in the memory, 64 bits on nearly all computers of today, since a list can never be longer than the memory. And for things that will grow, such as money in the smallest coin or points in time, take <code>i64</code>.</p>
<p>How much does the choice matter for the space? Take a table with 10 million ages. As <code>u8</code> they need 10 million bytes, about 10 megabytes. As <code>i64</code> they need eight times that, 80 megabytes. For a single age this is completely irrelevant. For the table it decides whether everything fits in the fast part of the memory.</p>
{note('Pick the smallest type that is always big enough. A u8 for a person’s age is fine. A u8 for the number of people in a city is not.', 'tip')}
''', kw=['integer', 'i32', 'u8', 'usize', 'isize', 'literal', 'hex', 'binary'])

K.lesson('overflow', 'When a number does not fit: overflow', f'''
<h3>When the counter goes round</h3>
<p>The bicycle counter shows 999, and you ride on for another kilometre. All three wheels turn, and it shows 000. The counter is not broken. It has only run out of wheels. But whoever buys the bicycle now believes that it is new.</p>
<p>This is precisely what happens with whole numbers in a computer. It is called overflow, like a bucket that runs over. In a <code>u8</code> there is 250, and 10 are to be added. 260 would be right. It does not fit.</p>
{run('boom')}
<h3>Stopping is the friendly answer</h3>
<p>The first call works: 200 plus 50 is 250. In the second the program stops with &ldquo;attempt to add with overflow&rdquo;, and the message also says in which line, line 2.</p>
<p>This is the behaviour of the draft version that you get with <code>cargo run</code>. In the clean copy with <code>--release</code> this check is left out for speed. The number then goes round like the bicycle counter: 260 minus 256 is 4. No message, nothing. That is why such mistakes should show themselves while you are testing, and that is what the draft version is for.</p>
{run('overflow')}
{viz('rsint')}
<h3>Four ways of saying what you want</h3>
<p>Often you know quite well what is supposed to happen when it no longer fits. Then you say it.</p>
<p><code>checked_add</code> asks: does it fit. If yes, you get <code>Some</code> with the result, otherwise <code>None</code>. In the last line of the output you see <code>Some(255)</code>, because 250 plus 5 just about fits. Take this one if an overflow is a mistake that you want to react to, for example with money.</p>
<p><code>wrapping_add</code> deliberately goes round, and 4 comes out. You need this for counters that are supposed to begin again, and for calculating checksums.</p>
<p><code>saturating_add</code> stops at the end and gives 255. This is what the volume control does: if you turn further than loud, it stays loud. It does not jump to quiet.</p>
<p><code>overflowing_add</code> gives you both, the 4 and a <code>true</code> that says that it went round.</p>
<p>In the animation you can choose the type, both numbers and the operation yourself. Try 3 minus 5 with <code>u32</code>. The result would be minus 2, and a type without a sign cannot hold that. Many people stumble over this one, as subtracting does not look dangerous.</p>
{scene('Ariane 5 and the number that did not fit', '<p>On 4 June 1996 the first Ariane 5 rocket broke up 37 seconds after launch. Software converted a 64 bit floating point value about horizontal speed into a 16 bit signed integer. The value was too big, the conversion failed, and the guidance system shut down. A clear rule about what happens when a number does not fit, plus a test, would have saved the rocket. In Rust you choose: <code>checked</code>, <code>wrapping</code>, <code>saturating</code> or <code>try_from</code>.</p>')}
<h3>What Ariane 5 has to do with your program</h3>
<p>It was not a programming beginner who made that mistake. The piece of software came from the previous rocket, where the number had always been small enough. The new rocket flew a different course, and the number got larger. The assumption had been right for years, and it was written down nowhere.</p>
<p>This is the usual way in which overflows come about. When it is being written, everybody knows that the number will never get that big. So a good question for every <code>u8</code> and every <code>as</code> in your code is: who says so, and will it still be true in five years.</p>
{note('Overflow is not undefined behaviour in Rust, unlike signed overflow in C. Debug builds panic and release builds wrap, both well defined. You can turn the checks on in release with overflow-checks = true in Cargo.toml.', 'exam')}
''', kw=['overflow', 'checked_add', 'wrapping_add', 'saturating_add', 'panic', 'Ariane 5'])

K.lesson('floats', 'Floating point numbers and maths', f'''
<h3>A third of a litre</h3>
<p>You have a measuring jug with marks at every tenth of a litre and are supposed to measure out a third of a litre. You can come close. 0.3 is a bit too little, 0.33 would be better if there were finer marks, but however fine the marks are, a third never falls exactly on one of them.</p>
<p>Computers have this trouble with numbers where we would not expect it. Their marks are halves, quarters, eighths, sixteenths and so on. A half fits exactly. A tenth never does. So for 0.1 the computer takes the nearest mark, and this is a tiny bit off.</p>
{run('floats')}
<h3>The famous line</h3>
<p>0.1 plus 0.2 gives 0.30000000000000004. Both numbers were a tiny bit off, and in adding them the errors came together. The deviation sits in the seventeenth place. For the weight of a parcel this is completely irrelevant. For the question &ldquo;is this equal to 0.3&rdquo; it is not, and this is why the third line says <code>false</code>.</p>
<p>The fourth line shows what to do about it. Do not ask whether two such numbers are equal. Ask whether they are close enough together: subtract one from the other, take away the sign with <code>abs()</code>, and see whether the difference is smaller than a billionth.</p>
<p>Below this you see the difference between whole and decimal. <code>7 / 2</code> is 3, since with whole numbers the remainder falls under the table. <code>7.0 / 2.0</code> is 3.5. The decimal point decides, and not whether the result would come out nicely.</p>
{table(['Expression', 'Result', 'Why'], [
    ['<code>7 / 2</code>', '3', 'Integer division drops the fraction'],
    ['<code>7.0 / 2.0</code>', '3.5', 'Float division'],
    ['<code>-7 / 2</code>', '-3', 'Rounds toward zero'],
    ['<code>-7 % 2</code>', '-1', 'The remainder takes the sign of the left side'],
    ['<code>1.0 / 0.0</code>', 'inf', 'Floats have infinity. Integer division by zero panics'],
    ['<code>0.1 + 0.2 == 0.3</code>', 'false', 'Binary floats cannot store 0.1 exactly'],
])}
<h3>Numbers that are not numbers</h3>
<p>In the fifth row you see <code>inf</code>, infinite. If you divide 1.0 by 0.0, the program does not stop. With whole numbers it would, as there is no value for infinity there.</p>
<p>And there is one more that is not in the table: <code>NaN</code>, &ldquo;not a number&rdquo;. You get it for 0.0 divided by 0.0, or for the square root of a negative number. NaN has a strange property. It is not equal to anything, not even to itself. If something in your calculation becomes NaN, everything that comes after it becomes NaN too. If you see it in a result, look for the first place where it turned up.</p>
{note('Never store money as f64. Use whole paise or cents in an i64, or a decimal crate such as rust_decimal.', 'warn')}
<h3>Why money is counted in whole coins</h3>
<p>Let us calculate what goes wrong. A cash desk adds up 0.10 ten times. You expect 1.0. With floating point numbers 0.9999999999999999 comes out. If the program now asks whether the customer has paid enough, the answer is no.</p>
<p>If you count in the smallest coin instead, then it is ten times 10, and that is exactly 100, always. You only put in the decimal point when you show it on the screen.</p>
''', kw=['f64', 'f32', 'float', 'division', 'remainder', 'precision'])

K.lesson('chars', 'bool and char', f'''
<h3>Yes, no, and a single letter</h3>
<p>A light switch has two positions. The type for this is <code>bool</code>, named after the mathematician George Boole, and it can be <code>true</code> or <code>false</code>. It would only need one bit, but it takes up a whole byte, because a computer cannot give an address to anything smaller. It is like posting a single stamp in an envelope: the envelope is the smallest thing that the post carries.</p>
<p>A <code>char</code> is a single character. It stands in single quotation marks, <code>'z'</code>. Whatever people write somewhere in the world fits in there: a Greek letter, a Chinese character, a heart, a crab.</p>
{run('chars')}
<h3>Why a letter needs four bytes</h3>
<p>In the first decades of computers one byte was enough for a letter, because people only thought of English. 256 possibilities, and everything had a place. Then the rest of the world joined in. Today there is a list called Unicode with over 150,000 characters, and each one has a number in it. The crab has 129,408, as the output says. This does not fit in one byte, nor in two, since those only reach up to 65,535. So Rust takes four for each <code>char</code>, and there is room for all of them.</p>
<p>The line with <code>'A' + 2 = C</code> shows that letters are really numbers. A is 65, two more is 67, and that is C. And <code>'7'.is_ascii_digit()</code> is a question to the character: are you a digit. Note that <code>'7'</code> is not the number 7. It is the drawn sign, with the number 55 in the list.</p>
{note("'a' with single quotes is a char. \"a\" with double quotes is a string slice of type &amp;str. Mixing them up gives error E0308 mismatched types.", 'warn')}
''', kw=['bool', 'char', 'Unicode', 'emoji', '4 bytes'])

K.lesson('compound', 'Tuples and arrays', f'''
<h3>The parcel and the egg box</h3>
<p>There are two ways of putting several things together. In a parcel to your grandmother there are socks, a letter and a photograph. Three different things, and what matters is which is which. An egg box has places for ten eggs. Everything the same, and what matters is only which place.</p>
<p>The parcel is a tuple in Rust. The egg box is an array.</p>
{run('compound')}
<h3>Taking it apart</h3>
<p><code>("Asha", 14, 91.5)</code> is a tuple made of a text, a whole number and a decimal number. In the next line it is unpacked into three names. If you need only one part, you write <code>student.0</code> for the first. Counting begins at zero, as nearly everywhere in programming.</p>
<p>In the array <code>days</code> there are five texts, and <code>days[2]</code> is the third, &ldquo;Wed&rdquo;. <code>[0; 4]</code> is a short form for &ldquo;four times zero&rdquo;, and this is practical if you need a thousand of them.</p>
<p>The length is a part of the type of an array. <code>[i32; 5]</code> and <code>[i32; 6]</code> are two different types, as different as an egg box for five and one for six. That sounds strict, but this way the compiler knows precisely how much space it needs. If you want a list that grows, you will take <code>Vec</code>, and it comes in the next section.</p>
<p>The last line shows <code>()</code>, the empty tuple. It is a parcel with nothing in it. It is called unit and is always there when a function has nothing to give back.</p>
<h3>What happens when you reach too far</h3>
<p><code>days[7]</code> does not exist. In this case the compiler already sees it, because both the length and the position are written down there, and it refuses to build the program. If the position is only worked out later, the program stops at that point with a clear message, as you saw in chapter 1.1. It never reads what lies next to it.</p>
{mem('An array <code>[i32; 5]</code> is 5 numbers side by side, 20 bytes, usually on the stack. A tuple stores its parts side by side too, possibly with padding between them. For a list that grows or shrinks, use <code>Vec</code> from Ownership and data 2.3.')}
''', kw=['tuple', 'array', 'unit', 'index', 'destructuring'])

K.lesson('cast', 'Converting between types', f'''
<h3>Pouring from one jug into another</h3>
<p>Pouring a small glass of water into a large jug always works. The other way round you should look first. If you pour without looking, the kitchen is under water, and in the glass there is some of it, only nobody knows how much was lost.</p>
<p>In a program you often have to turn one kind of number into another. Rust never does this by itself. If you want to add an <code>i32</code> to an <code>i64</code>, the compiler stops and asks you to pour one of them over first. This is annoying at the beginning, but each time you see where something could get lost.</p>
{run('cast')}
<h3>Going through the surprises</h3>
<p><code>300 as u8</code> gives 44. The lowest 8 wheels are kept and the rest is thrown away, and that is 300 minus 256. The <code>as</code> is the pouring without looking.</p>
<p><code>9.99 as i32</code> gives 9. It is cut off and not rounded. If you want to round, write <code>9.99_f64.round() as i32</code>.</p>
<p><code>-1 as u8</code> gives 255. In minus 1 all wheels stand at one, and if you read this pattern without a sign, it is 255.</p>
<p><code>1e10 as u8</code> gives 255 as well, but for a different reason. When coming from a floating point number, <code>as</code> stops at the edge instead of going round. The same little word, two different behaviours. That is one more reason to use it sparingly.</p>
<p>Then come the two lines with <code>try_from</code>. This is the look into the glass before pouring. For 300 there is an <code>Err</code> with the reason <code>PosOverflow</code>, too large on the positive side. For 200 there is the 200.</p>
{table(['Way', 'Example', 'Can lose data?'], [
    ['<code>as</code>', '<code>300_i32 as u8</code> is 44', 'Yes, silently'],
    ['<code>From</code> / <code>into()</code>', '<code>u32::from(7_u8)</code>', 'No, only for safe widenings'],
    ['<code>TryFrom</code> / <code>try_into()</code>', '<code>u8::try_from(300)</code> is Err', 'No, it reports the problem'],
    ['<code>parse</code>', '<code>"42".parse::&lt;u8&gt;()</code>', 'No, Err if the text is not a valid number'],
])}
<h3>Which way for which case</h3>
<p>From small to large, for instance from <code>u8</code> to <code>u32</code>, take <code>from</code> or <code>into</code>. It always works, and because of that the compiler only allows it where nothing can be lost.</p>
<p>From large to small take <code>try_from</code>, and decide what happens if it does not fit.</p>
<p>From text take <code>parse</code>.</p>
<p>And <code>as</code> is left for those cases where you know what you are doing, for example a length as a floating point number for working out an average. If you find <code>as</code> in other people&rsquo;s code, it is a good place to look twice.</p>
<h3>A second example: the apple harvest in Lana</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Magdalena runs a small packing station for apples near Lana in South Tyrol. A sorting machine counts the apples of each crate and sends the number to a small program that somebody wrote years ago. There the number was put in a <code>u8</code>. In a crate there were always about 180 apples, and so there was plenty of room.</p>
<p>This year a small kind of apple comes for the first time, and 290 fit in a crate. The program was built with <code>--release</code>. The display shows 34. 290 minus 256 is 34, and the machine believes that the crate is nearly empty and sends it back to be filled up.</p>
<p>Magdalena stands in front of a full crate that keeps going round in circles.</p>
<p>The repair is one word long: <code>u16</code> instead of <code>u8</code>, up to 65,535. But then she talks about it with her nephew, who looks after the program, and they go through all the numbers together. The weight per crate in grams, up to 20,000, a <code>u16</code> is enough. The total weight of a day in grams is up to 40 million, there it takes a <code>u32</code>. The total for the season is 60 times that, 2.4 billion, and that still fits in a <code>u32</code>, but only by a hair, as it ends at 4.29 billion. So they take <code>u64</code> and never have to think about it again.</p>
<p>And wherever the number comes from outside, <code>try_from</code> now stands in place of <code>as</code>. If it ever does not fit again, the display shows &ldquo;count not possible&rdquo; and not a wrong number that looks right.</p>
{ladder(
    '<p>Each value has a kind: whole number, decimal, true or false, letter, or a group. Rust always knows which.</p>',
    '<p>Integers come in fixed widths. Overflow panics in debug and wraps in release. Use checked, wrapping or saturating methods to say what you mean, and try_from for conversions that might fail.</p>',
    '<p>f32 and f64 follow IEEE 754. NaN is not equal to itself, so floats implement PartialEq but not Eq, and PartialOrd but not Ord. That is why you cannot call sort on a Vec of f64 directly, you use sort_by with total_cmp.</p>',
    '<p>usize matches the pointer width of the target. On a 64 bit target it is 8 bytes, on wasm32 it is 4. Code that casts usize to u32 must think about such targets, which is why clippy warns about cast_possible_truncation.</p>')}
<h3>A wrong belief: with 64 bits I am always on the safe side</h3>
<p>One could simply take <code>i64</code> and <code>f64</code> everywhere. For most small programs this is even a reasonable rule. But it only moves the edge further away, it does not remove it. Seconds multiplied by a billion, for a time in nanoseconds, fill an <code>i64</code> after 292 years. That is far away. Two large numbers multiplied together are there at once: 4 billion times 4 billion no longer fits.</p>
<p>And with floating point numbers more bits do not help against the measuring jug problem. 0.1 is never exact, no matter how fine the marks are.</p>
''', kw=['as', 'try_from', 'From', 'into', 'cast', 'conversion'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look for five numbers in your surroundings, such as the number of floors in a building, the temperature outside, the price of a coffee, your telephone number and the distance to the moon in metres. Decide on a type for each. With the telephone number there is a trap: you never calculate with it, and it can begin with a zero. So it is not a number at all but a text.</p>
{recap([
    '<b>Integers</b>: i8 to i128 (signed), u8 to u128 (unsigned), isize and usize. Default i32.',
    '<b>Overflow</b> panics in debug, wraps in release. Say what you mean with checked, wrapping or saturating.',
    '<b>Floats</b>: f64 is the default. 0.1 + 0.2 is not exactly 0.3. Integer division drops the fraction.',
    '<b>char</b> is a 4 byte Unicode character in single quotes. <b>bool</b> is true or false.',
    '<b>Tuples</b> mix types, <b>arrays</b> repeat one type with a fixed length. Convert with as, From and TryFrom.'],
    'Foundations 3.1: functions, statements and expressions.')}
{files('Two tasks: a safe score adder and an average of an array.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What range does a u8 hold?', ['-128 to 127', '0 to 255', '0 to 65,535', 'Any whole number'], 1, '8 bits, no sign.', '2 to the power 8 is 256 values.')
K.quiz('e', 'Which type is the default for <code>let x = 3.5;</code>?', ['f32', 'f64', 'i32', 'decimal'], 1, 'The more precise one.', 'f64 is the default float.')
K.quiz('e', "Which is a char?", ["'a'", '"a"', 'a', '[a]'], 0, 'Single quotes.', 'Double quotes make a string slice.')
K.quiz('e', 'What does <code>7 / 2</code> give for two integers?', ['3.5', '3', '4', 'An error'], 1, 'Whole numbers only.', 'The fraction is dropped.')
K.quiz('m', 'A u8 holds 250 and you add 10 in a debug build. What happens?', ['It becomes 260', 'The program panics: attempt to add with overflow', 'It becomes 255', 'Compile error'], 1, 'Debug checks.', 'In release it would wrap to 4.')
K.quiz('m', 'What does <code>250u8.saturating_add(10)</code> give?', ['4', '255', '260', 'None'], 1, 'Stops at the edge.', 'Saturating clamps to the max.')
K.quiz('m', 'How many bytes is a Rust char?', ['1', '2', '4', '8'], 2, 'Any Unicode scalar.', 'That is why it can hold the crab emoji.')
K.quiz('m', 'What is <code>300_i32 as u8</code>?', ['255', '44', '300', 'A panic'], 1, 'Low 8 bits.', '300 minus 256 is 44.')
K.quiz('h', 'Why is <code>0.1 + 0.2 == 0.3</code> false?', ['A Rust bug', 'Binary floating point cannot store 0.1 or 0.2 exactly', 'f64 is too small', 'Integer division'], 1, 'IEEE 754.', 'Compare with a tolerance.')
K.quiz('h', 'What is <code>-7 % 2</code> in Rust?', ['1', '-1', '0', '3'], 1, 'Sign of the left side.', 'Use rem_euclid for a result that is never negative.')
K.quiz('h', 'Which conversion reports failure instead of losing data?', ['as', 'u8::try_from', 'into', 'transmute'], 1, 'Try.', 'It returns Result.')
K.quiz('x', 'Why can you not call <code>.sort()</code> on a <code>Vec&lt;f64&gt;</code>?', ['Vec cannot sort', 'f64 is not Ord because NaN is not comparable, use sort_by(f64::total_cmp)', 'f64 is too big', 'It needs unsafe'], 1, 'Total order.', 'NaN breaks the rules sort needs.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'How many different values can a u8 hold?', '256', '2 to the power of the bits.', ['u8 has 8 bits.', '2 to the 8 is 256.', eq('0 to 255 is 256 values')], check=256)
K.calc('e', 'What is <code>17 % 5</code>?', '2', 'Remainder.', ['17 = 3 times 5 + 2.', 'The remainder is what is left.', eq('17 % 5 = 2')], check=2)
K.calc('m', 'In a release build, what is 250_u8 + 10 after wrapping?', '4', '260 minus 256.', ['260 does not fit in u8.', 'Wrap: subtract 256.', eq('260 - 256 = 4')], check=4)
K.calc('m', 'What is <code>300_i32 as u8</code>?', '44', 'Keep the low 8 bits.', ['300 in binary is 1_0010_1100.', 'Drop everything above 8 bits.', eq('300 - 256 = 44')], check=44)
K.calc('h', 'What is the largest value of an i16?', '32767', '2 to the 15, minus 1.', ['i16 has 15 value bits and a sign bit.', '2 to the 15 = 32,768.', eq('32,768 - 1 = 32,767')], check=32767)
K.calc('h', 'An array <code>[i32; 5]</code> uses how many bytes?', '20', '4 bytes each.', ['An i32 is 32 bits = 4 bytes.', '5 of them side by side.', eq('5 &times; 4 = 20 bytes')], check=20)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('bonus', 'e', 'A score that never overflows',
         '<p>Write <code>add_bonus(score: u8, bonus: u8) -&gt; u8</code>. The score must stop at 255 instead of panicking or wrapping. Use a saturating method.</p>',
         '''
fn add_bonus(score: u8, bonus: u8) -> u8 {
    todo!()
}
''', [('add_bonus(200, 50)', '250u8'), ('add_bonus(250, 10)', '255u8'), ('add_bonus(0, 0)', '0u8')],
         '''
fn add_bonus(score: u8, bonus: u8) -> u8 {
    score.saturating_add(bonus)
}
''', 'score.saturating_add(bonus).', '<p>Games often use saturating maths for health and scores.</p>')
K.assign('average', 'm', 'Average of an array',
         '<p>Write <code>average(marks: [u32; 5]) -&gt; f64</code>. Add the five marks, convert the sum to f64 with <code>as f64</code> and divide by 5.0.</p>',
         '''
fn average(marks: [u32; 5]) -> f64 {
    todo!()
}
''', [('average([80, 90, 70, 60, 100])', '80.0'), ('average([1, 2, 3, 4, 5])', '3.0'), ('average([0, 0, 0, 0, 1])', '0.2')],
         '''
fn average(marks: [u32; 5]) -> f64 {
    let mut sum = 0;
    for m in marks {
        sum += m;
    }
    sum as f64 / 5.0
}
''', 'Sum as u32 first, then sum as f64 / 5.0.', '<p>Converting before dividing keeps the fraction. 1 / 5 in integers would be 0.</p>')

K.must('Integer types', 'i8 to i128 and u8 to u128, plus isize and usize for sizes. The default is i32. u8 holds 0 to 255.')
K.must('Overflow', 'Debug builds panic, release builds wrap. Use checked_, wrapping_ or saturating_ methods to choose.')
K.must('Floats', 'f64 is the default. Do not compare floats with ==, and do not keep money in floats.')
K.must('char and bool', 'char is 4 bytes and holds any Unicode scalar value in single quotes. bool is true or false.')
K.must('Tuples, arrays, casts', 'Tuples mix types, arrays have one type and a fixed length. as can lose data, try_from reports it.')

T = K.topic(
    slug='rs-types', topic='rs-types', step=(2, 'Values and types', 'rs-f2', 'Variables, mutability, shadowing, and every basic data type.', 'Beginner'),
    title='Data types: numbers, chars, tuples and arrays', short='Data types', badge='2.2', minutes=50,
    lead='Every scalar and compound type in Rust: integer sizes and overflow, floats and their traps, bool and 4 byte chars, tuples, arrays and safe conversions.',
    desc='Rust data types, integer types, i32, u8, usize, overflow, checked_add, wrapping_add, saturating_add, f64, float precision, char Unicode, bool, tuple, array, unit, as cast, try_from, Ariane 5',
    summary='Integers and overflow, floats, chars, tuples, arrays and conversions.',
    keywords=['integer', 'overflow', 'float', 'char', 'tuple', 'array', 'cast'],
    recap='<p>Rust knows the type of every value. Choose integer sizes on purpose, handle overflow on purpose, and convert with try_from when a value might not fit.</p>',
    added='2026-12-03')
