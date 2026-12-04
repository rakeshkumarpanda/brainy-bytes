# Foundations 2.1: variables, mutability, constants and shadowing. Follows The Rust Programming Language chapter 3.1
# (immutable by default, mut, const with a type and UPPER_SNAKE_CASE, shadowing with the x = 5, x + 1, inner x * 2
# example that prints 12 then 6), the Rust Reference on let statements, constants and statics, and real rustc 1.100.1
# errors (E0384 cannot assign twice to immutable variable, unused variable warnings).
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-vars')
K = RKit()

K.code('immut', r'''
fn main() {
    let x = 5;
    println!("The value of x is: {x}");
    x = 6;
    println!("The value of x is: {x}");
}
''', fail=True)

K.code('mutable', r'''
fn main() {
    let mut x = 5;
    println!("The value of x is: {x}");
    x = 6;
    println!("The value of x is: {x}");
    x += 10;          // the same as x = x + 10
    println!("after += 10, x is: {x}");
}
''')

K.code('shadow', r'''
fn main() {
    let x = 5;
    let x = x + 1;            // a new x that hides the old one
    {
        let x = x * 2;        // another x, only inside this block
        println!("The value of x in the inner scope is: {x}");
    }
    println!("The value of x is: {x}");
}
''')

K.code('retype', r'''
fn main() {
    let spaces = "   ";          // a piece of text
    let spaces = spaces.len();   // now a number: shadowing may change the type
    println!("there are {spaces} spaces");

    let mut total = 0;
    for price in [120, 45, 80] {
        total += price;
    }
    let total = total;           // freeze it: from here on total cannot change
    println!("bill total = {total}");
}
''')

K.code('consts', r'''
const SECONDS_IN_HOUR: u32 = 60 * 60;
const SPEED_LIMIT_KMH: u32 = 50;
static APP_NAME: &str = "Brainy Bytes";

fn main() {
    let hours = 3;
    println!("{APP_NAME}: {hours} hours is {} seconds", hours * SECONDS_IN_HOUR);
    let speed = 62;
    if speed > SPEED_LIMIT_KMH {
        println!("{speed} km/h is {} over the limit", speed - SPEED_LIMIT_KMH);
    }
}
''')

K.code('unused', r'''
fn main() {
    let total = 10;
    let _ignored = 99;     // a leading underscore says "unused on purpose"
    let (a, b) = (3, 4);   // let can unpack a tuple into two names
    println!("total = {total}, a + b = {}", a + b);
}
''')

K.lesson('let', 'let makes a variable', f'''
{talk('A variable is a name for a value, like a labelled box. In Rust you make one with let. let x equals 5 puts 5 in a box called x. The big surprise for people coming from other languages is that this box is sealed: by default a Rust variable cannot change. If you try to put a new value in it, the compiler stops with an error. This is on purpose. When a value cannot change, you can read the code and know for sure what it holds, and many bugs never happen.')}
{wwh('A name bound to a value with <code>let</code>. It is <b>immutable</b> (cannot change) unless you write <code>let mut</code>.',
     'Most values never need to change. Making that the default prevents accidental changes, which matter a lot in big programs and with threads.',
     'The compiler tracks every assignment. Assigning twice to an immutable variable is error E0384.')}
{run('immut')}
{compiler('Read the error from the top: what went wrong (cannot assign twice to immutable variable), where (line 4), why (first assignment on line 2), and the help line that tells you to write <code>let mut x</code>.')}
<p>Think of a birthday on an ID card. It is written once and should never change. If a clerk could rub it out and write a new one, you could never trust the card. Rust variables are like that card, unless you ask for a pencil with <code>mut</code>.</p>
''', kw=['let', 'immutable', 'E0384', 'variable'])

K.lesson('mut', 'mut lets a value change', f'''
{talk('When a value really needs to change, such as a score or a counter, add the word mut. let mut x equals 5 makes a changeable box. Now x equals 6 is fine. Compound assignment like plus equals and times equals also works on mut variables. Rust has no plus plus or minus minus operators, so you write x plus equals 1.')}
{run('mutable')}
{table(['You write', 'It means', 'Allowed when'], [
    ['<code>x = 6</code>', 'replace the value', 'x is mut'],
    ['<code>x += 10</code>', 'x = x + 10', 'x is mut'],
    ['<code>x -= 1</code>', 'x = x - 1 (Rust has no x--)', 'x is mut'],
    ['<code>x *= 2</code>, <code>x /= 2</code>, <code>x %= 3</code>', 'multiply, divide, remainder', 'x is mut'],
])}
{note('If you add mut but never change the value, the compiler warns: variable does not need to be mutable. Listen to it, and keep mut only where needed.', 'tip')}
''', kw=['mut', 'mutable', 'compound assignment', '+='])

K.lesson('shadow', 'Shadowing: reuse a name for a new value', f'''
{talk('Shadowing means making a new variable with the same name as an old one. let x equals x plus 1 does not change the old x. It makes a brand new x, and from then on the name x means the new one. Inside a block in curly braces, a shadow lasts only until the closing brace, and then the outer x is visible again. In this example the inner x is 12, and after the block x is 6 again.')}
{run('shadow')}
{viz('rsshadow')}
{versus('Shadowing compared with mut', ['', 'let x = x + 1 (shadowing)', 'x = x + 1 (mut)'], [
    ['Makes a new variable', 'Yes', 'No, same box'],
    ['Can change the type', 'Yes, text to number is fine', 'No, the type is fixed'],
    ['Needs mut', 'No', 'Yes'],
    ['Old value', 'Still exists, hidden', 'Gone, overwritten'],
], 'Use shadowing to transform a value step by step (often with a new type). Use mut for values that keep changing, like counters.')}
{run('retype')}
{mem('Each shadowed x is a separate slot on the stack. The block x disappears at the closing brace, so the outer x was never touched. That is why it still prints 6.')}
''', kw=['shadowing', 'scope', 'block', 'type change'])

K.lesson('const', 'Constants and statics', f'''
{talk('A constant is a value fixed forever, known when the program is compiled. You write const, a name in upper case with underscores, a type, and a value. Constants can be declared anywhere, even outside functions, and the compiler pastes the value wherever it is used. A static is similar but lives at one fixed place in memory for the whole run of the program. Use const for numbers like seconds in an hour or a speed limit.')}
{run('consts')}
{table(['Kind', 'Example', 'Rules'], [
    ['<code>let</code>', '<code>let x = 5;</code>', 'Inside functions, type can be inferred, can be shadowed'],
    ['<code>let mut</code>', '<code>let mut n = 0;</code>', 'Inside functions, value can change'],
    ['<code>const</code>', '<code>const MAX: u32 = 100;</code>', 'Type required, UPPER_SNAKE_CASE, value known at compile time, never mut'],
    ['<code>static</code>', '<code>static NAME: &amp;str = "app";</code>', 'One fixed address for the whole program, type required, <code>static mut</code> needs unsafe'],
])}
{note('Naming: variables and functions use snake_case (total_price). Constants and statics use UPPER_SNAKE_CASE. Types use CamelCase. The compiler warns if you break these rules.', 'exam')}
''', kw=['const', 'static', 'naming', 'snake_case', 'compile time'])

K.lesson('more', 'Unpacking, unused names and inference', f'''
{talk('let can unpack a tuple into several names at once. If you make a variable and never use it, the compiler warns you, because it may be a mistake. Start the name with an underscore to say it is unused on purpose. You also rarely need to write types, because the compiler infers them from how the value is used. When it cannot guess, such as when parsing text into a number, you add a type like colon u32.')}
{run('unused')}
{steps('How the compiler infers a type', [
    '<code>let n = 5;</code> has no other clue, so a whole number defaults to <code>i32</code>.',
    '<code>let f = 2.5;</code> defaults to <code>f64</code>.',
    '<code>let v = Vec::new(); v.push(3u8);</code> the push tells it v is <code>Vec&lt;u8&gt;</code>.',
    '<code>let g = "42".parse();</code> is an error (E0284, type annotations needed) until you write <code>let g: u32 = ...</code> or <code>"42".parse::&lt;u32&gt;()</code>.',
])}
{ladder(
    '<p>A variable is a labelled box. In Rust the box is sealed unless you say mut.</p>',
    '<p>let binds a pattern to a value. Bindings are immutable by default, mut allows reassignment, and shadowing introduces a new binding with the same name, possibly of a new type.</p>',
    '<p>Immutability is about the binding. Interior mutability types (Cell, RefCell, Mutex) can still change through a shared reference, which you meet in Memory and concurrency. Constants are inlined at each use, statics have one address and must be Sync.</p>',
    '<p>The type checker uses Hindley Milner style inference within a function body. Function signatures are never inferred, which keeps inference local, error messages clear and APIs stable.</p>')}
''', kw=['tuple unpacking', 'underscore', 'unused variable', 'type inference', 'i32 default'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>let</b> makes an immutable variable. Assigning again is error E0384.',
    '<b>let mut</b> allows changes, including <code>+=</code>. Rust has no ++.',
    '<b>Shadowing</b> (<code>let x = x + 1</code>) makes a new variable, can change the type, and ends at the block end.',
    '<b>const</b> needs a type and an UPPER_SNAKE_CASE name. <b>static</b> has one fixed address.',
    '<b>Inference</b>: whole numbers default to i32, decimals to f64. Add a type when the compiler asks.'],
    'Foundations 2.2: the data types of Rust.')}
{files('Two tasks: a running total with mut and a step by step transform with shadowing.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'By default, a Rust variable made with let is', ['Mutable', 'Immutable', 'Global', 'Null'], 1, 'Sealed box.', 'Add mut to allow changes.')
K.quiz('e', 'Which line makes a changeable counter?', ['let count = 0;', 'let mut count = 0;', 'const count = 0;', 'mut count = 0;'], 1, 'Two words.', 'let mut.')
K.quiz('e', 'Which is the Rust way to add one?', ['x++', 'x += 1', 'x =+ 1', 'inc x'], 1, 'No ++.', 'x must be mut.')
K.quiz('e', 'How should a constant be named?', ['camelCase', 'snake_case', 'UPPER_SNAKE_CASE', 'Any way'], 2, 'Shouting letters.', 'The compiler warns otherwise.')
K.quiz('m', 'What does this print?', ['12 then 12', '12 then 6', '6 then 6', 'It does not compile'], 1, 'The inner x ends at the brace.', 'Shadowing inside a block does not touch the outer x.', code='let x = 5;\nlet x = x + 1;\n{\n    let x = x * 2;\n    println!("{x}");\n}\nprintln!("{x}");')
K.quiz('m', 'Which error code means cannot assign twice to an immutable variable?', ['E0382', 'E0384', 'E0499', 'E0308'], 1, 'Assign twice.', 'E0382 is use after move, E0499 two mutable borrows, E0308 mismatched types.')
K.quiz('m', 'Which can change the type of a name?', ['mut', 'Shadowing with a new let', 'const', 'static'], 1, 'A brand new variable.', '<code>let spaces = spaces.len();</code> is fine.')
K.quiz('m', 'Without any other clue, <code>let n = 5;</code> has type', ['u8', 'i32', 'i64', 'usize'], 1, 'Default integer.', 'Decimals default to f64.')
K.quiz('h', 'Why does this fail?', ['Strings cannot be counted', 'mut cannot change the type: len() is a usize, not a &str', 'Missing semicolon', 'spaces is a keyword'], 1, 'mut keeps the type.', 'Use shadowing: <code>let spaces = spaces.len();</code>', code='let mut spaces = "   ";\nspaces = spaces.len();')
K.quiz('h', 'What is true of const but not of let?', ['It can be mut', 'It must have a written type and a value known at compile time', 'It can be shadowed inside functions only', 'It is stored on the heap'], 1, 'Compile time.', 'The value is inlined where used.')
K.quiz('x', 'Is a static mut variable safe to change from anywhere?', ['Yes, like a global in C', 'No, reading or writing it needs unsafe because the compiler cannot prove no data race', 'Only in release builds', 'Only with const'], 1, 'Threads.', 'Prefer atomics or a Mutex for shared state.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '<code>let mut x = 5; x += 10; x -= 3;</code> What is x?', '12', 'Do each step.', ['5 + 10 = 15.', '15 minus 3.', eq('x = 12')], check=12)
K.calc('e', '<code>let x = 4; let x = x * 3; let x = x - 2;</code> What is x at the end?', '10', 'Each let uses the previous x.', ['x = 4.', 'x = 4 times 3 = 12.', eq('x = 12 - 2 = 10')], check=10)
K.calc('m', '<code>let x = 2; { let x = x * 10; } let y = x + 1;</code> What is y?', '3', 'The block x does not leak out.', ['Outer x is 2.', 'The block x (20) ends at the brace.', eq('y = 2 + 1 = 3')], check=3)
K.calc('m', 'With <code>const SECONDS_IN_HOUR: u32 = 60 * 60;</code> how many seconds are in 5 hours?', '18000', 'Multiply.', ['60 times 60 = 3,600.', '5 times 3,600.', eq('18,000 seconds')], check=18000)
K.calc('h', '<code>let mut t = 0; for p in [120, 45, 80] { t += p; } let t = t * 2;</code> What is t?', '490', 'Sum then double.', ['120 + 45 + 80 = 245.', 'Shadow t with 245 times 2.', eq('t = 490')], check=490)
K.calc('h', 'A speed limit const is 50 and the speed is 62. How many km/h over the limit?', '12', 'Subtract.', ['62 minus 50.', 'Both u32, the result fits.', eq('12 km/h over')], check=12)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('total', 'e', 'Add up a shopping list',
         '<p>Write <code>total(prices: &amp;[u32]) -&gt; u32</code>. Use <code>let mut sum = 0;</code> and a for loop over <code>prices</code> to add every price.</p>',
         '''
fn total(prices: &[u32]) -> u32 {
    todo!()
}
''', [('total(&[120, 45, 80])', '245u32'), ('total(&[])', '0u32'), ('total(&[7])', '7u32')],
         '''
fn total(prices: &[u32]) -> u32 {
    let mut sum = 0;
    for p in prices {
        sum += p;
    }
    sum
}
''', 'for p in prices gives each price, sum += p adds it.', '<p>The last line has no semicolon, so its value is returned. You learn why in Foundations 3.1. prices.iter().sum() does the same in one line.</p>')
K.assign('celsius', 'm', 'Shadow a value step by step',
         '<p>Write <code>to_fahrenheit(text: &amp;str) -&gt; i32</code>. The text is a whole Celsius number with spaces, for example " 30 ". Use shadowing: <code>let c = text.trim();</code>, then <code>let c: i32 = c.parse().unwrap();</code>, then return c times 9 divided by 5 plus 32 (whole number maths).</p>',
         '''
fn to_fahrenheit(text: &str) -> i32 {
    todo!()
}
''', [('to_fahrenheit(" 30 ")', '86'), ('to_fahrenheit("0")', '32'), ('to_fahrenheit("-40")', '-40'), ('to_fahrenheit("100\\n")', '212')],
         '''
fn to_fahrenheit(text: &str) -> i32 {
    let c = text.trim();
    let c: i32 = c.parse().unwrap();
    c * 9 / 5 + 32
}
''', 'Two lets with the same name c, the second one is an i32.', '<p>Shadowing lets one name follow a value through its changes of type, without names like c_text and c_num.</p>')

K.must('Immutable by default', 'let x = 5 cannot be reassigned. Assigning again is error E0384.')
K.must('mut', 'let mut allows reassignment and += style operators. Rust has no ++ or --.')
K.must('Shadowing', 'A new let with the same name makes a new variable, may change the type, and ends at the closing brace of its block.')
K.must('const and static', 'const NAME: Type = value, known at compile time and inlined. static has one fixed address, static mut needs unsafe.')
K.must('Inference', 'Integers default to i32 and decimals to f64. Write a type when the compiler cannot infer one, for example after parse.')

T = K.topic(
    slug='rs-vars', topic='rs-vars', step=(2, 'Values and types', 'rs-f2', 'Variables, mutability, shadowing, and every basic data type.', 'Beginner'),
    title='Variables, mutability and shadowing', short='Variables', badge='2.1', minutes=40,
    lead='How let makes immutable variables, when to add mut, how shadowing reuses a name for a new value, and how const and static differ.',
    desc='Rust variables, let, mut, immutable by default, E0384, shadowing, scope, block, const, static, UPPER_SNAKE_CASE, snake_case, type inference, unused variable underscore',
    summary='let, mut, shadowing, const and static, with the real compiler errors.',
    keywords=['let', 'mut', 'shadowing', 'const', 'static'],
    recap='<p>Variables are immutable unless you add mut. Shadowing makes a new variable with the same name, and const holds values fixed at compile time.</p>',
    added='2026-12-03')
