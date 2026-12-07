# Foundations 3.1: functions, statements and expressions, comments and printing. Follows The Rust Programming Language
# chapter 3.3 (fn, snake_case, parameters need types, statements do not return values, a block is an expression, the
# last expression without a semicolon is the return value, error E0308 with "remove this semicolon"), chapter 3.4
# (comments), the std::fmt documentation ({}, {:?}, {:#?}, width, precision, alignment, named and inline arguments),
# rustdoc comments (/// and //!) and the never type ! stable since Rust 1.100.0 (12 November 2026).
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-funcs')
K = RKit()

K.code('basic', r'''
fn main() {
    say_hello("Ravi");
    let area = rectangle_area(4, 7);
    println!("area = {area}");
    println!("bmi = {:.1}", bmi(68.0, 1.72));
}

fn say_hello(name: &str) {
    println!("Hello, {name}!");
}

fn rectangle_area(width: u32, height: u32) -> u32 {
    width * height              // no semicolon: this value is returned
}

fn bmi(weight_kg: f64, height_m: f64) -> f64 {
    weight_kg / (height_m * height_m)
}
''')

K.code('blocks', r'''
fn main() {
    let y = {
        let x = 3;
        x + 1                   // the block's value
    };
    println!("y = {y}");

    let marks = 72;
    let grade = if marks >= 90 { "A" } else if marks >= 60 { "B" } else { "C" };
    println!("grade {grade}");

    let nothing = ();          // what a block ending in ; gives back
    println!("{nothing:?}");
}
''')

K.code('semi', r'''
fn plus_one(x: i32) -> i32 {
    x + 1;
}

fn main() {
    println!("{}", plus_one(5));
}
''', fail=True)

K.code('early', r'''
fn ticket_price(age: u32) -> u32 {
    if age < 5 {
        return 0;                // leave early: small children are free
    }
    if age >= 60 {
        return 50;
    }
    100
}

fn main() {
    for age in [3, 30, 65] {
        println!("age {age}: {} rupees", ticket_price(age));
    }
}
''')

K.code('tuple', r'''
fn min_max(values: &[i32]) -> (i32, i32) {
    let mut lo = values[0];
    let mut hi = values[0];
    for &v in values {
        if v < lo { lo = v; }
        if v > hi { hi = v; }
    }
    (lo, hi)
}

fn main() {
    let temps = [31, 27, 35, 29, 33];
    let (low, high) = min_max(&temps);
    println!("lowest {low}, highest {high}, range {}", high - low);
}
''')

K.code('fmt', r'''
fn main() {
    let name = "Asha";
    let pi = 3.14159265;
    let items = vec![3, 1, 4];
    println!("{name} has {} items", items.len());
    println!("{:?}", items);             // Debug format
    println!("{:>8}|", name);            // right align in 8
    println!("{:<8}|", name);            // left align
    println!("{:^8}|", name);            // centre
    println!("{pi:.2}");                 // 2 decimals
    println!("{:08.3}", pi);             // width 8, zero padded
    println!("{:b} {:x} {:o}", 10, 255, 8);
    eprintln!("this line goes to standard error");
    let text = format!("{name}-{}", 42);
    println!("{text}");
}
''')

K.code('recur', r'''
fn factorial(n: u64) -> u64 {
    if n == 0 { 1 } else { n * factorial(n - 1) }
}

fn main() {
    println!("5! = {}", factorial(5));
}
''')

K.lesson('fn', 'Writing functions', f'''
{talk('A function is a named recipe. You write fn, a name in snake case, round brackets with the inputs, called parameters, and a body in curly braces. Every parameter must have a type. If the function gives back a value, you write an arrow and the return type after the brackets. Functions can be written before or after main, the order does not matter.')}
{run('basic')}
{wwh('A named block of code with typed inputs (parameters) and an optional typed output (return type).',
     'To reuse a calculation, give it a clear name and test it on its own.',
     'Call it with its name and arguments: <code>rectangle_area(4, 7)</code>. The body runs and the last expression is the result.')}
{table(['Part', 'Example', 'Rule'], [
    ['Name', '<code>rectangle_area</code>', 'snake_case'],
    ['Parameters', '<code>(width: u32, height: u32)</code>', 'Every parameter needs a type'],
    ['Return type', '<code>-&gt; u32</code>', 'Leave it out when nothing is returned (then it is unit ())'],
    ['Body', '<code>{{ width * height }}</code>', 'The last expression is the value returned'],
])}
''', kw=['fn', 'function', 'parameter', 'return type', 'snake_case'])

K.lesson('expr', 'Statements and expressions', f'''
{talk('This is one of the most important ideas in Rust. An expression is something that gives back a value, like 5 plus 6, a function call, or a whole block in curly braces. A statement does an action and gives back nothing, like a let line. Adding a semicolon to the end of an expression turns it into a statement and throws the value away. That is why the last line of a function has no semicolon: it is the value the function returns.')}
{run('blocks')}
{viz('rsexpr')}
{run('semi')}
{compiler('error[E0308]: mismatched types. The function promised i32, but the body gives back the unit type () because of the semicolon. The help line says exactly what to do: remove this semicolon to return this value.')}
{table(['Code', 'Kind', 'Value'], [
    ['<code>let x = 5;</code>', 'Statement', 'none'],
    ['<code>5 + 6</code>', 'Expression', '11'],
    ['<code>{{ let a = 2; a * 3 }}</code>', 'Expression (a block)', '6'],
    ['<code>a * 3;</code>', 'Statement (expression with a semicolon)', '() unit'],
    ['<code>if x > 0 {{ 1 }} else {{ 2 }}</code>', 'Expression', '1 or 2'],
])}
''', kw=['statement', 'expression', 'semicolon', 'block', 'E0308', 'unit'])

K.lesson('return', 'return, early exits and returning several values', f'''
{talk('You can still use the return keyword to leave a function early, for example when a child gets in free. Most Rust code uses return only for early exits and lets the last expression be the normal result. To give back several values, return a tuple and unpack it where you call the function.')}
{run('early')}
{run('tuple')}
{note('A function that never returns at all, like one that exits the process or loops forever, has the return type <code>!</code>, called the never type. It became fully stable in Rust 1.100 (November 2026).', 'tip')}
''', kw=['return', 'early return', 'tuple return', 'never type'])

K.lesson('print', 'Printing and formatting', f'''
{talk('println prints a line, print prints without a new line, and eprintln prints to the error stream. format makes a String instead of printing. Inside the curly braces you can put a variable name directly, a colon question mark for the debug view, a dot and a number for decimal places, and arrows for alignment. These all come from the standard formatting system called std fmt.')}
{run('fmt')}
{table(['Placeholder', 'Meaning', 'Example output'], [
    ['<code>{{}}</code>', 'Display, for people', 'Asha'],
    ['<code>{{name}}</code>', 'A variable by name', 'Asha'],
    ['<code>{{:?}}</code>', 'Debug, for programmers', '[3, 1, 4]'],
    ['<code>{{:#?}}</code>', 'Debug, pretty printed on many lines', ''],
    ['<code>{{:.2}}</code>', '2 decimal places', '3.14'],
    ['<code>{{:&gt;8}}</code> <code>{{:&lt;8}}</code> <code>{{:^8}}</code>', 'Right, left, centre in 8 columns', ''],
    ['<code>{{:08.3}}</code>', 'Width 8, zero padded, 3 decimals', '0003.142'],
    ['<code>{{:b}}</code> <code>{{:x}}</code> <code>{{:o}}</code>', 'Binary, hex, octal', '1010 ff 10'],
])}
''', kw=['println!', 'format!', 'eprintln!', 'Debug', 'Display', 'formatting'])

K.lesson('comments', 'Comments and documentation', f'''
{talk('Two slashes start a comment that the compiler ignores. Three slashes start a documentation comment that describes the next item. cargo doc turns those into a website, and code examples inside them are run as tests. Two slashes and an exclamation mark describe the whole file or crate.')}
{table(['Comment', 'Used for'], [
    ['<code>// note</code>', 'A normal comment for readers of the code'],
    ['<code>/* ... */</code>', 'A block comment, rarely used'],
    ['<code>/// Adds one.</code>', 'Documentation of the next function, struct or module'],
    ['<code>//! A crate for ...</code>', 'Documentation of the whole file or crate'],
])}
{run('recur')}
{mem('Each call of factorial gets its own stack frame with its own n. factorial(5) waits for factorial(4), and so on down to factorial(0). Then the answers multiply back up: 1, 1, 2, 6, 24, 120. Press Run line by line to watch the frames.')}
{ladder(
    '<p>A function is a named recipe. You give it inputs and it gives back an answer.</p>',
    '<p>Functions have typed parameters and a return type. The last expression of the body is the result. A semicolon turns an expression into a statement whose value is unit.</p>',
    '<p>Rust is expression oriented: if, match, loop and blocks are all expressions. Diverging expressions like return, break, panic!() and loop without break have type ! and can stand in for any type.</p>',
    '<p>The calling convention, inlining and tail position matter for performance. Rust does not guarantee tail call elimination, so deep recursion can overflow the stack. The become keyword for guaranteed tail calls is still an unstable feature.</p>')}
''', kw=['comments', 'doc comments', 'cargo doc', 'recursion', 'stack frame'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>fn</b> name(param: Type) -&gt; Return {{ body }}. Every parameter has a type.',
    '<b>Expressions</b> give values, <b>statements</b> do not. A semicolon turns an expression into a statement.',
    '<b>The last expression</b> of a block is its value, so functions usually end without a semicolon. Use return for early exits.',
    '<b>Formatting</b>: {{}}, {{name}}, {{:?}}, {{:.2}}, {{:&gt;8}}. format! makes a String.',
    '<b>Comments</b>: // for readers, /// for documentation that cargo doc publishes and tests.'],
    'Foundations 3.2: if, match, loop, while and for.')}
{files('Two tasks: a ticket price with early return and a min and max returned as a tuple.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which keyword starts a function?', ['func', 'function', 'fn', 'def'], 2, 'Two letters.', 'fn name() { }')
K.quiz('e', 'Must every parameter have a type?', ['No, it is inferred', 'Yes', 'Only in main', 'Only for numbers'], 1, 'Signatures are written out.', 'Inference stays inside function bodies.')
K.quiz('e', 'What does <code>{:?}</code> print?', ['Nothing', 'The Debug view of a value', 'A question mark', 'An error'], 1, 'For programmers.', '[3, 1, 4] for a Vec.')
K.quiz('m', 'Why does a function body often end without a semicolon?', ['Style only', 'The last expression is the return value, a semicolon would throw it away', 'Semicolons are optional in Rust', 'It is faster'], 1, 'Expression versus statement.', 'Otherwise you get E0308.')
K.quiz('m', 'What is the value of this block?', ['3', '4', '()', 'It does not compile'], 1, 'Last expression.', 'x + 1 with x = 3.', code='{\n    let x = 3;\n    x + 1\n}')
K.quiz('m', 'What does a block that ends with <code>a * 3;</code> give back?', ['a * 3', '()', '0', 'null'], 1, 'The unit type.', 'A statement has no value.')
K.quiz('m', 'How do you return two values?', ['return a, b', 'Return a tuple like (lo, hi)', 'Use two return lines', 'It is impossible'], 1, 'Group them.', 'Unpack with <code>let (lo, hi) = f();</code>')
K.quiz('h', 'Which comment becomes documentation on docs.rs and runs its examples as tests?', ['// comment', '/// comment', '# comment', '-- comment'], 1, 'Three slashes.', 'cargo test runs doc examples.')
K.quiz('h', 'What does <code>println!("{:>5}|", "ab")</code> print?', ['ab   |', '   ab|', ' ab  |', 'ab|'], 1, 'Right align in 5.', 'Three spaces then ab.')
K.quiz('h', 'Is <code>if</code> an expression in Rust?', ['No, a statement', 'Yes, it gives a value, so both branches must have the same type', 'Only with else if', 'Only inside match'], 1, 'let grade = if ...', 'Mismatched branch types give E0308.')
K.quiz('x', 'What type does <code>std::process::exit(1)</code> return?', ['()', 'i32', '! (never)', 'Result'], 2, 'It never comes back.', 'The never type coerces to any type, stable since 1.100.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'rectangle_area(4, 7) returns width times height. What is it?', '28', 'Multiply.', ['width 4.', 'height 7.', eq('4 &times; 7 = 28')], check=28)
K.calc('e', 'With a block <code>let y = { let x = 3; x + 1 };</code> what is y?', '4', 'Last expression of the block.', ['x is 3 inside.', 'x + 1 has no semicolon.', eq('y = 4')], check=4)
K.calc('m', 'ticket_price returns 0 below age 5, 50 from age 60 and 100 otherwise. What do ages 3, 30 and 65 pay together?', '150', 'Add each price.', ['age 3: 0.', 'age 30: 100, age 65: 50.', eq('0 + 100 + 50 = 150')], check=150)
K.calc('m', 'What is factorial(6)?', '720', '6 times 5!.', ['5! = 120.', '6 times 120.', eq('720')], check=720)
K.calc('h', 'BMI is weight divided by height squared. For 68 kg and 1.72 m, give 1 decimal.', '23.0', 'Square the height first.', ['1.72 &times; 1.72 = 2.9584.', '68 / 2.9584 = 22.99.', eq('about 23.0')], check=23.0, tol=0.05)
K.calc('h', 'min_max([31, 27, 35, 29, 33]) gives (27, 35). What is the range high minus low?', '8', 'Subtract.', ['low 27.', 'high 35.', eq('35 - 27 = 8')], check=8)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('fare', 'e', 'Bus fare with early return',
         '<p>Write <code>fare(km: u32) -&gt; u32</code>. Up to 2 km costs 10. Above that, each extra km costs 5 more. Use <code>return</code> for the short trip and let the last expression handle the rest.</p>',
         '''
fn fare(km: u32) -> u32 {
    todo!()
}
''', [('fare(1)', '10u32'), ('fare(2)', '10u32'), ('fare(5)', '25u32'), ('fare(0)', '10u32')],
         '''
fn fare(km: u32) -> u32 {
    if km <= 2 {
        return 10;
    }
    10 + (km - 2) * 5
}
''', 'For 5 km: 10 + 3 &times; 5.', '<p>The early return keeps the main formula simple and safe: km - 2 is never below zero.</p>')
K.assign('stats', 'm', 'Return a tuple',
         '<p>Write <code>sum_and_avg(values: &amp;[i32]) -&gt; (i32, f64)</code> that returns the sum and the average. Assume the slice is not empty.</p>',
         '''
fn sum_and_avg(values: &[i32]) -> (i32, f64) {
    todo!()
}
''', [('sum_and_avg(&[2, 4, 6])', '(12, 4.0)'), ('sum_and_avg(&[5])', '(5, 5.0)'), ('sum_and_avg(&[1, 2])', '(3, 1.5)')],
         '''
fn sum_and_avg(values: &[i32]) -> (i32, f64) {
    let mut sum = 0;
    for v in values {
        sum += v;
    }
    (sum, sum as f64 / values.len() as f64)
}
''', 'Convert both sum and len to f64 before dividing.', '<p>Returning a tuple is the light way to give back two related values. For more, use a struct.</p>')

K.must('Function shape', 'fn name(param: Type) -> Return { body }. Parameters always need types. Names are snake_case.')
K.must('Expressions', 'Blocks, if and function calls are expressions with values. let is a statement.')
K.must('Semicolon rule', 'The last expression without a semicolon is the value. Adding a semicolon gives unit () and often E0308.')
K.must('return', 'Use return for early exits. Return several values as a tuple.')
K.must('Formatting', '{} Display, {:?} Debug, {:.2} decimals, {:>8} alignment, format! builds a String, /// writes docs.')

T = K.topic(
    slug='rs-funcs', topic='rs-funcs', step=(3, 'Functions and flow', 'rs-f3', 'Functions, expressions, decisions and loops.', 'Beginner'),
    title='Functions, statements and expressions', short='Functions', badge='3.1', minutes=45,
    lead='Write functions with typed parameters and return values, learn the expression rule that makes the last line the result, format output and document your code.',
    desc='Rust functions, fn, parameters, return type, statements and expressions, semicolon, block value, unit type, E0308, early return, tuple return, println format, Debug, Display, doc comments, recursion, never type',
    summary='Functions, the expression rule, return, formatting and comments.',
    keywords=['fn', 'expression', 'statement', 'return', 'println', 'format'],
    recap='<p>Rust functions return their last expression. A semicolon turns a value into a statement, which is the most common beginner error and the compiler explains it.</p>',
    added='2026-12-03')
