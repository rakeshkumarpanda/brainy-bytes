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
{talk('Rust is a statically typed language. That means the compiler knows the type of every value before the program runs. A type tells the computer how much memory to use and what you can do with a value. Rust has four simple scalar types: integers, floating point numbers, booleans and characters. It also has compound types that group values: tuples and arrays.')}
{wwh('A type says what kind of value something is: a whole number, a decimal, true or false, a letter, or a group of values.',
     'Knowing every type at compile time lets the compiler catch mistakes early and pick the exact amount of memory.',
     'You write the type after a colon, like <code>let age: u8 = 12;</code>, or let the compiler infer it.')}
{table(['Group', 'Types', 'Example'], [
    ['Signed integers', '<code>i8 i16 i32 i64 i128 isize</code>', '<code>-7</code>'],
    ['Unsigned integers', '<code>u8 u16 u32 u64 u128 usize</code>', '<code>255</code>'],
    ['Floating point', '<code>f32 f64</code>', '<code>3.14</code>'],
    ['Boolean', '<code>bool</code>', '<code>true</code>, <code>false</code>'],
    ['Character', '<code>char</code>', "<code>'z'</code>, <code>'🦀'</code>"],
    ['Tuple', '<code>(i32, f64, &amp;str)</code>', '<code>(1, 2.5, "hi")</code>'],
    ['Array', '<code>[i32; 5]</code>', '<code>[1, 2, 3, 4, 5]</code>'],
])}
''', kw=['types', 'scalar', 'static typing', 'compound'])

K.lesson('ints', 'Integers', f'''
{talk('An integer is a whole number. The letter i means signed, which can be negative, and u means unsigned, only zero or positive. The number is how many bits it uses. A u8 uses 8 bits and holds 0 to 255. An i8 holds minus 128 to 127. When you do not say, Rust uses i32. isize and usize are as wide as a memory address, 64 bits on most computers today, and usize is the type for lengths and indexes. You can write underscores in numbers to make them readable, like 1 underscore 000.')}
{run('ints')}
{table(['Type', 'Bits', 'Smallest', 'Largest', 'Typical use'], [
    ['<code>u8</code>', '8', '0', '255', 'Bytes, colour channels, ages'],
    ['<code>i32</code>', '32', '-2,147,483,648', '2,147,483,647', 'The default whole number'],
    ['<code>u32</code>', '32', '0', '4,294,967,295', 'Counts, IDs'],
    ['<code>i64</code>', '64', 'about -9.2 &times; 10<sup>18</sup>', 'about 9.2 &times; 10<sup>18</sup>', 'Money in paise or cents, timestamps'],
    ['<code>u128</code>', '128', '0', 'about 3.4 &times; 10<sup>38</sup>', 'Very big IDs, cryptography'],
    ['<code>usize</code>', '64 on a 64 bit computer', '0', 'about 1.8 &times; 10<sup>19</sup>', 'Lengths and indexes'],
])}
{note('Pick the smallest type that is always big enough. A u8 for a person’s age is fine. A u8 for the number of people in a city is not.', 'tip')}
''', kw=['integer', 'i32', 'u8', 'usize', 'isize', 'literal', 'hex', 'binary'])

K.lesson('overflow', 'When a number does not fit: overflow', f'''
{talk('What happens if a u8 holding 250 gets 10 added? 260 does not fit. In a debug build, Rust stops the program with a panic that says attempt to add with overflow. In a release build it does not check, for speed, and the value wraps around to 4, like a car odometer rolling over. Because silent wrapping can hide bugs, Rust gives you methods that say exactly what you want: checked add gives None when it does not fit, wrapping add wraps on purpose, and saturating add stops at the largest value.')}
{run('boom')}
{run('overflow')}
{viz('rsint')}
{scene('Ariane 5 and the number that did not fit', '<p>On 4 June 1996 the first Ariane 5 rocket broke up 37 seconds after launch. Software converted a 64 bit floating point value about horizontal speed into a 16 bit signed integer. The value was too big, the conversion failed, and the guidance system shut down. A clear rule about what happens when a number does not fit, plus a test, would have saved the rocket. In Rust you choose: <code>checked</code>, <code>wrapping</code>, <code>saturating</code> or <code>try_from</code>.</p>')}
{note('Overflow is not undefined behaviour in Rust, unlike signed overflow in C. Debug builds panic and release builds wrap, both well defined. You can turn the checks on in release with overflow-checks = true in Cargo.toml.', 'exam')}
''', kw=['overflow', 'checked_add', 'wrapping_add', 'saturating_add', 'panic', 'Ariane 5'])

K.lesson('floats', 'Floating point numbers and maths', f'''
{talk('Numbers with a decimal point are floating point numbers. Rust has f32 and f64, and f64 is the default because it is more precise and just as fast on modern computers. Floating point cannot store most decimals exactly, so 0.1 plus 0.2 is not exactly 0.3. Compare floats with a small tolerance instead of double equals. Dividing two integers drops the remainder, so 7 divided by 2 is 3. The percent sign gives the remainder.')}
{run('floats')}
{table(['Expression', 'Result', 'Why'], [
    ['<code>7 / 2</code>', '3', 'Integer division drops the fraction'],
    ['<code>7.0 / 2.0</code>', '3.5', 'Float division'],
    ['<code>-7 / 2</code>', '-3', 'Rounds toward zero'],
    ['<code>-7 % 2</code>', '-1', 'The remainder takes the sign of the left side'],
    ['<code>1.0 / 0.0</code>', 'inf', 'Floats have infinity. Integer division by zero panics'],
    ['<code>0.1 + 0.2 == 0.3</code>', 'false', 'Binary floats cannot store 0.1 exactly'],
])}
{note('Never store money as f64. Use whole paise or cents in an i64, or a decimal crate such as rust_decimal.', 'warn')}
''', kw=['f64', 'f32', 'float', 'division', 'remainder', 'precision'])

K.lesson('chars', 'bool and char', f'''
{talk('A bool is either true or false and uses one byte. A char is one Unicode character, written in single quotes. In Rust a char is 4 bytes, so it can hold any letter from any language, symbols and even emoji like the crab. Double quotes make text, a string, which is a different type you meet soon.')}
{run('chars')}
{note("'a' with single quotes is a char. \"a\" with double quotes is a string slice of type &amp;str. Mixing them up gives error E0308 mismatched types.", 'warn')}
''', kw=['bool', 'char', 'Unicode', 'emoji', '4 bytes'])

K.lesson('compound', 'Tuples and arrays', f'''
{talk('A tuple groups a fixed number of values that can have different types, like a name, an age and marks. You can unpack it with let, or read one part with dot zero, dot one and so on. An array holds a fixed number of values of the same type, like the five weekdays. Its length is part of its type. Arrays live on the stack and Rust checks every index. The empty tuple, written as two round brackets, is called unit. Functions that return nothing return unit.')}
{run('compound')}
{mem('An array <code>[i32; 5]</code> is 5 numbers side by side, 20 bytes, usually on the stack. A tuple stores its parts side by side too, possibly with padding between them. For a list that grows or shrinks, use <code>Vec</code> from Ownership and data 2.3.')}
''', kw=['tuple', 'array', 'unit', 'index', 'destructuring'])

K.lesson('cast', 'Converting between types', f'''
{talk('Rust never changes a type behind your back. Adding an i32 to an i64 is an error until you convert one of them. The keyword as does quick conversions, but it can lose information: 300 as u8 keeps only the low 8 bits and gives 44. The safer way is try from, which returns a Result: Ok if the value fits, Err if it does not. From and into are for conversions that can never fail, like u8 into u32.')}
{run('cast')}
{table(['Way', 'Example', 'Can lose data?'], [
    ['<code>as</code>', '<code>300_i32 as u8</code> is 44', 'Yes, silently'],
    ['<code>From</code> / <code>into()</code>', '<code>u32::from(7_u8)</code>', 'No, only for safe widenings'],
    ['<code>TryFrom</code> / <code>try_into()</code>', '<code>u8::try_from(300)</code> is Err', 'No, it reports the problem'],
    ['<code>parse</code>', '<code>"42".parse::&lt;u8&gt;()</code>', 'No, Err if the text is not a valid number'],
])}
{ladder(
    '<p>Each value has a kind: whole number, decimal, true or false, letter, or a group. Rust always knows which.</p>',
    '<p>Integers come in fixed widths. Overflow panics in debug and wraps in release. Use checked, wrapping or saturating methods to say what you mean, and try_from for conversions that might fail.</p>',
    '<p>f32 and f64 follow IEEE 754. NaN is not equal to itself, so floats implement PartialEq but not Eq, and PartialOrd but not Ord. That is why you cannot call sort on a Vec of f64 directly, you use sort_by with total_cmp.</p>',
    '<p>usize matches the pointer width of the target. On a 64 bit target it is 8 bytes, on wasm32 it is 4. Code that casts usize to u32 must think about such targets, which is why clippy warns about cast_possible_truncation.</p>')}
''', kw=['as', 'try_from', 'From', 'into', 'cast', 'conversion'])

K.lesson('recap', 'Chapter summary', f'''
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
