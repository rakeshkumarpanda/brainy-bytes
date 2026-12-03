# Memory and concurrency 3.6: macros. Follows The Rust Programming Language chapter 20.5 (macro_rules!, the
# simplified vec! definition, $( ),* repetition, procedural macros: custom derive, attribute-like and
# function-like, the separate proc-macro crate, syn and quote), The Little Book of Rust Macros (fragment specifiers
# expr, ident, ty, tt, literal and others, recursion, hygiene, "no rules expected the token" errors), the std docs
# for stringify!, concat!, line!, file!, dbg! and derive, and the cargo-expand tool. Outputs below are real runs
# with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-macros')
K = RKit()

K.code('hello', r'''
macro_rules! greet {
    () => {
        println!("Hello from a macro!")
    };
    ($name:expr) => {
        println!("Hello, {}!", $name)
    };
}

fn main() {
    greet!();             // matches the first rule
    greet!("Asha");       // matches the second rule
    greet!(String::from("Ravi") + " and Meera");   // any expression works
}
''')

K.code('myvec', r'''
macro_rules! my_vec {
    ( $( $x:expr ),* $(,)? ) => {      // zero or more expressions, an optional trailing comma
        {
            let mut v = Vec::new();
            $(
                v.push($x);            // this line repeats once for every $x
            )*
            v
        }
    };
}

fn main() {
    let a: Vec<i32> = my_vec![];
    let b = my_vec![1, 2, 3];
    let c = my_vec!["red", "green",];
    println!("{a:?} {b:?} {c:?}");
}
''')

K.code('frags', r'''
macro_rules! getter {
    ($name:ident, $t:ty, $value:expr) => {
        fn $name() -> $t {      // the macro writes a whole function for us
            $value
        }
    };
}

getter!(max_players, u8, 4);
getter!(game_title, &'static str, "Space Race");

macro_rules! show {
    ($e:expr) => {
        println!("{} = {:?}", stringify!($e), $e)   // stringify! turns code into text
    };
}

fn main() {
    show!(max_players());
    show!(game_title());
    show!(2 + 3 * 4);
}
''')

K.code('recursive', r'''
macro_rules! max_of {
    ($x:expr) => { $x };
    ($x:expr, $($rest:expr),+) => {
        { let a = $x; let b = max_of!($($rest),+); if a > b { a } else { b } }
    };
}

macro_rules! count {
    () => { 0usize };
    ($head:tt $($tail:tt)*) => { 1usize + count!($($tail)*) };
}

fn main() {
    println!("max_of!(3) = {}", max_of!(3));
    println!("max_of!(4, 9, 2, 7) = {}", max_of!(4, 9, 2, 7));
    println!("count!(a b c d e) = {}", count!(a b c d e));
}
''')

K.code('hygiene', r'''
macro_rules! double_it {
    ($e:expr) => {{
        let x = 2;          // this x belongs to the macro
        $e * x
    }};
}

macro_rules! bad_square {
    ($e:expr) => { $e * $e };
}

fn main() {
    let x = 10;
    println!("double_it!(x) = {}", double_it!(x));    // our x, not the macro's
    let mut calls = 0;
    let mut next = || { calls += 1; 3 };
    println!("bad_square!(next()) = {}", bad_square!(next()));
    println!("next() was called {calls} times");     // the expression ran twice
}
''')

K.code('norule', r'''
macro_rules! pair {
    ($a:expr, $b:expr) => { ($a, $b) };
}

fn main() {
    let p = pair!(1; 2);
    println!("{p:?}");
}
''', fail=True)

K.code('builtin', r'''
#[derive(Debug, Clone, PartialEq, Default)]
struct Settings {
    volume: u8,
    dark_mode: bool,
    name: String,
}

fn main() {
    let a = Settings::default();               // from derive(Default)
    let mut b = a.clone();                     // from derive(Clone)
    b.volume = 7;
    println!("{a:?}");                         // from derive(Debug)
    println!("a == b: {}", a == b);            // from derive(PartialEq)
    println!("{}", concat!("built from ", "three ", "pieces"));
    println!("this is line {} of {}", line!(), file!());
    let total = dbg!(b.volume * 2) + 1;        // dbg! prints to stderr and gives the value back
    println!("total {total}");
}
''')

K.lesson('why', 'Code that writes code', f'''
{talk('You have used macros since your first program: println, vec, format, assert. The exclamation mark gives them away. A macro runs while the program is being compiled and writes Rust code for you, a bit like a rubber stamp that prints a whole block of text in one press. Functions cannot take a different number of arguments each time or create new functions and structs. Macros can.')}
{versus('Functions or macros', ['', 'Function', 'Macro'], [
    ['Runs', 'When the program runs', 'When the program compiles'],
    ['Number of arguments', 'Fixed', 'Any, it matches patterns'],
    ['Can create new items', 'No', 'Yes: functions, structs, impls'],
    ['Error messages', 'Clear', 'Can be harder to read'],
    ['Rule of thumb', 'Use first', 'Use when a function cannot do the job'],
], 'println! is a macro because it checks the format string against the arguments while compiling.')}
{scene('Checked SQL and JSON without hand written code', '<p>The sqlx library has a query! macro that connects to your development database while compiling and checks that the SQL is valid and that the column types match your Rust variables, so a typo in a column name is a compile error, not a crash at night. serde’s derive macro writes all the code to turn a struct into JSON and back. Both save thousands of lines that people used to write by hand.</p>')}
''', kw=['macro', 'macros', 'println!', 'vec!', 'compile time', 'sqlx', 'serde derive'])

K.lesson('rules', 'macro_rules!: matching patterns', f'''
{talk('A declarative macro is a list of rules, a bit like match arms. Each rule has a pattern on the left and a template on the right. The compiler tries the rules from top to bottom and uses the first pattern that matches the code you wrote. Pieces of the input are captured into variables that start with a dollar sign, like $name.')}
{run('hello')}
{run('frags')}
{table(['Fragment', 'Matches', 'Example'], [
    ['<code>expr</code>', 'An expression', '<code>2 + 3</code>, <code>f(x)</code>'],
    ['<code>ident</code>', 'A name', '<code>max_players</code>'],
    ['<code>ty</code>', 'A type', '<code>Vec&lt;u8&gt;</code>'],
    ['<code>literal</code>', 'A literal value', '<code>4</code>, <code>"hi"</code>'],
    ['<code>pat</code>', 'A pattern', '<code>Some(x)</code>'],
    ['<code>block</code>', 'A block in braces', '<code>{{ a + b }}</code>'],
    ['<code>tt</code>', 'Any single token tree', '<code>a</code>, <code>(1, 2)</code>'],
])}
{run('norule')}
{compiler('error: no rules expected <code>;</code> The pattern expects a comma between the two expressions, and the input has a semicolon, so no rule matches. The compiler shows which rule came closest.')}
''', kw=['macro_rules!', 'fragment specifier', 'expr', 'ident', 'ty', 'tt', 'stringify!', 'no rules expected'])

K.lesson('repeat', 'Repetition and recursion', f'''
{talk('The real power is repetition. $( ... ),* means: this part, any number of times, separated by commas. Use + for one or more, and ? for zero or one. In the template, $( ... )* writes the inside once for each captured item. This is exactly how vec! works. Macros can also call themselves, peeling off one item at a time, like counting sweets by taking one out of the bag each turn.')}
{run('myvec')}
{viz('rsmacro')}
{run('recursive')}
{steps('How max_of!(4, 9, 2) expands', [
    'The first rule needs exactly one expression, so it does not match. The second rule takes $x = 4 and $rest = 9, 2.',
    'It writes: let a = 4, let b = max_of!(9, 2), then pick the bigger.',
    'max_of!(9, 2) expands the same way, with b = max_of!(2).',
    'max_of!(2) matches the first rule and becomes just 2.',
    'The finished code compares 2, 9 and 4, and the answer is 9. All of this happened during compiling.'])}
''', kw=['repetition', '$( ),*', 'recursion', 'vec!', 'my_vec', 'count', 'trailing comma'])

K.lesson('hygiene', 'Hygiene and common traps', f'''
{talk('Rust macros are hygienic: a variable made inside the macro cannot clash with a variable of the same name in your code. That avoids a classic C bug. But a macro still pastes code, so an argument used twice is run twice. If the argument has a side effect, like reading the next line of input, it happens twice.')}
{run('hygiene')}
{table(['Trap', 'Fix'], [
    ['Argument used twice runs twice', 'Bind it once: <code>let v = $e</code>'],
    ['Template has several statements', 'Wrap the template in double braces so it is one block'],
    ['Macro used before it is defined', 'macro_rules! must appear above its use, or use #[macro_export]'],
    ['Hard to see what was generated', 'Install <code>cargo install cargo-expand</code> and run <code>cargo expand</code>'],
])}
''', kw=['hygiene', 'side effects', 'cargo expand', 'macro_export', 'double evaluation'])

K.lesson('proc', 'Derive and procedural macros', f'''
{talk('The second family is procedural macros. They are ordinary Rust functions that receive your code as a stream of tokens and return new tokens. They live in their own crate marked proc macro true and usually use the syn crate to read code and the quote crate to write it. There are three kinds: derive macros, attribute macros and function like macros.')}
{run('builtin')}
{table(['Kind', 'Looks like', 'Famous examples'], [
    ['Derive', '<code>#[derive(Serialize)]</code> on a struct or enum', 'serde, thiserror, clap::Parser'],
    ['Attribute', '<code>#[tokio::main]</code>, <code>#[get("/")]</code>', 'tokio, axum and actix routes, tracing instrument'],
    ['Function like', '<code>sqlx::query!("...")</code>', 'sqlx, html! in Yew'],
])}
{deep('What a derive macro writes', '<p>For <code>#[derive(PartialEq)]</code> on Settings the compiler writes <code>impl PartialEq for Settings</code> with an eq method that compares volume, then dark_mode, then name. A custom derive receives the struct as tokens, syn turns them into a tree, your code walks the fields, and quote builds the impl. Running cargo expand shows the generated code. Procedural macros run inside the compiler, so a slow one makes every build slow, which is one reason serde_derive and syn are among the most optimised crates.</p>')}
{ladder(
    '<p>Macros end with !, run while compiling and write code for you. println! and vec! are macros.</p>',
    '<p>macro_rules! matches patterns with fragments like expr, ident and ty, and repeats with $( ),*.</p>',
    '<p>Macros can recurse. They are hygienic, but an argument used twice runs twice. cargo expand shows the output.</p>',
    '<p>Procedural macros (derive, attribute, function like) live in a proc-macro crate and use syn and quote. Prefer functions and generics first, macros when they truly remove repetition.</p>')}
''', kw=['procedural macro', 'derive', 'attribute macro', 'proc-macro', 'syn', 'quote', 'TokenStream', 'dbg!'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'Macros run at <b>compile time</b> and write code. They end with !.',
    '<b>macro_rules!</b> rules match patterns with fragments: expr, ident, ty, tt.',
    '<b>$( ),*</b> repeats, and macros can call themselves.',
    'Macros are <b>hygienic</b>, but each use of an argument runs it again.',
    '<b>Derive, attribute and function like</b> procedural macros power serde, tokio and sqlx.'],
    'Real world Rust 4.1: command line tools.')}
{files('Three tasks: a square! macro, a recursive max_of!, and a hashmap! literal macro.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'How can you tell a macro call from a function call?', ['It is in capitals', 'It ends with an exclamation mark', 'It has no brackets', 'It starts with $'], 1, '!', 'println!, vec!, format!.')
K.quiz('e', 'When does a macro do its work?', ['At run time', 'While the program compiles', 'When you install Rust', 'Never'], 1, 'Compile time.', 'It writes code.')
K.quiz('e', 'Which keyword defines a declarative macro?', ['fn', 'macro', 'macro_rules!', 'define'], 2, 'macro_rules!.', 'With rules like match arms.')
K.quiz('m', 'What does $( $x:expr ),* match?', ['Exactly one expression', 'Zero or more expressions separated by commas', 'Only numbers', 'A block'], 1, 'Repetition.', '+ means one or more.')
K.quiz('m', 'Which fragment matches a name like max_players?', ['expr', 'ty', 'ident', 'block'], 2, 'Identifier.', 'Used to create functions.')
K.quiz('m', 'Why can println! not be an ordinary function?', ['It is too slow', 'It takes any number of arguments and checks the format string while compiling', 'It prints colours', 'It can'], 1, 'Variadic and checked.', 'Functions have a fixed list of parameters.')
K.quiz('m', 'What does stringify!(2 + 3) give?', ['5', 'The text "2 + 3"', 'An error', '23'], 1, 'Text.', 'It does not evaluate.')
K.quiz('h', 'A macro writes $e * $e and you pass next(). How many times does next() run?', ['Once', 'Twice', 'Never', 'Depends on the compiler'], 1, 'Pasted twice.', 'Bind it once with let.')
K.quiz('h', 'Which crates are most often used to write procedural macros?', ['serde and tokio', 'syn and quote', 'rand and regex', 'clap and anyhow'], 1, 'Parse and build tokens.', 'syn reads, quote writes.')
K.quiz('h', 'What does macro hygiene prevent?', ['Slow builds', 'Names inside the macro clashing with names at the call site', 'Panics', 'Unsafe code'], 1, 'Name clashes.', 'The macro’s x is a different x.')
K.quiz('x', 'Which tool shows the code a macro generated?', ['cargo fmt', 'cargo expand', 'cargo tree', 'cargo doc'], 1, 'Expand.', 'cargo install cargo-expand.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'my_vec![1, 2, 3] repeats v.push($x) how many times?', '3', 'Once per item.', ['Three expressions.', 'One push each.', eq('3')], check=3)
K.calc('e', 'count!(a b c d e) gives what number?', '5', 'One per token.', ['a, b, c, d, e.', '1 + 1 + 1 + 1 + 1 + 0.', eq('5')], check=5)
K.calc('m', 'With bad_square!(e) = e * e, what is bad_square!(1 + 2)? (The expr fragment keeps it grouped.)', '9', 'expr is one unit.', ['$e is (1 + 2) as one expression.', '3 × 3.', eq('9')], check=9)
K.calc('m', 'max_of!(4, 9, 2, 7) is expanded how many times in total, counting the first call?', '4', 'One per number.', ['4 items, each step removes one.', 'max_of!(7) is the last.', eq('4 expansions')], check=4)
K.calc('h', 'In a C style macro without grouping, SQUARE(1 + 2) expands to 1 + 2 * 1 + 2. What is the value?', '5', 'Multiplication first.', ['2 × 1 = 2.', '1 + 2 + 2.', eq('5, the C bug Rust avoids')], check=5)
K.calc('h', 'getter! is called twice and each call writes one function with one line of body. How many functions exist after expansion?', '2', 'One per call.', ['max_players and game_title.', 'Both are normal functions after expansion.', eq('2')], check=2)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('square', 'e', 'A square! macro',
         '<p>Finish <code>square!</code> so that <code>square!(x)</code> gives x times x for any expression, including <code>square!(1 + 2)</code> and expressions with side effects (evaluate the argument once).</p>',
         '''
macro_rules! square {
    ($e:expr) => {
        0 // replace this
    };
}
''', [('square!(4)', '16'), ('square!(1 + 2)', '9'), ('square!(-3)', '9')],
         '''
macro_rules! square {
    ($e:expr) => {{
        let v = $e;
        v * v
    }};
}
''', 'Use double braces and bind the expression once with let.', '<p>Binding once means square!(next()) calls next only one time.</p>')
K.assign('maxof', 'm', 'A recursive max_of!',
         '<p>Finish <code>max_of!</code> so it accepts one or more expressions separated by commas and gives the largest. Use two rules and recursion.</p>',
         '''
macro_rules! max_of {
    ($x:expr $(, $rest:expr)*) => {
        $x // replace this with two rules
    };
}
''', [('max_of!(5)', '5'), ('max_of!(1, 9, 4)', '9'), ('max_of!(-2, -8)', '-2')],
         '''
macro_rules! max_of {
    ($x:expr) => { $x };
    ($x:expr, $($rest:expr),+) => {{
        let a = $x;
        let b = max_of!($($rest),+);
        if a > b { a } else { b }
    }};
}
''', 'Rule one: a single $x. Rule two: $x then $($rest:expr),+ and call max_of! on the rest.', '<p>The single item rule must come first, or the compiler would try the longer rule and fail.</p>')
K.assign('hashmap', 'h', 'A hashmap! literal',
         '<p>Finish <code>hashmap!</code> so that <code>hashmap!{ "a" =&gt; 1, "b" =&gt; 2 }</code> builds a <code>HashMap&lt;&amp;str, i32&gt;</code>, allowing an optional trailing comma and the empty form <code>hashmap!{}</code>.</p>',
         '''
macro_rules! hashmap {
    ($($k:expr => $v:expr),* $(,)?) => {
        std::collections::HashMap::<&str, i32>::new() // fill it in
    };
}

fn sorted(m: std::collections::HashMap<&'static str, i32>) -> Vec<(&'static str, i32)> {
    let mut v: Vec<_> = m.into_iter().collect();
    v.sort();
    v
}
''', [('sorted(hashmap!{"a" => 1, "b" => 2})', '[("a", 1), ("b", 2)]'), ('sorted(hashmap!{"x" => 5,})', '[("x", 5)]'), ('sorted(hashmap!{}).len()', '0')],
         '''
macro_rules! hashmap {
    ($($k:expr => $v:expr),* $(,)?) => {{
        let mut m = std::collections::HashMap::<&str, i32>::new();
        $(
            m.insert($k, $v);
        )*
        m
    }};
}

fn sorted(m: std::collections::HashMap<&'static str, i32>) -> Vec<(&'static str, i32)> {
    let mut v: Vec<_> = m.into_iter().collect();
    v.sort();
    v
}
''', 'Make a mutable map, repeat <code>m.insert($k, $v)</code> with $( )*, then return m, all inside double braces.', '<p>The maplit crate offers exactly this macro. Since Rust 1.56 you can also write <code>HashMap::from([("a", 1)])</code> without a macro.</p>')

K.must('What macros are', 'Code that writes code while compiling. Calls end with !.')
K.must('macro_rules!', 'Rules with patterns and templates. Fragments: expr, ident, ty, tt, literal, pat, block.')
K.must('Repetition', '$( ),* zero or more, + one or more, ? optional. Recursion peels one item at a time.')
K.must('Traps', 'Hygiene stops name clashes, but each use of an argument runs it again. Bind it once.')
K.must('Procedural macros', 'derive, attribute and function like, in a proc-macro crate with syn and quote. cargo expand shows output.')

T = K.topic(
    slug='rs-macros', topic='rs-macros', step=(3, 'Unsafe and macros', 'rs-s3', 'The escape hatch below safe Rust and code that writes code.', 'Advanced'),
    title='Macros: code that writes code', short='Macros', badge='3.6', minutes=50,
    lead='Write declarative macros with macro_rules!, match fragments, repeat and recurse, avoid the classic traps, and see how derive and procedural macros power serde, tokio and sqlx.',
    desc='Rust macros, macro_rules!, declarative macro, fragment specifiers, expr, ident, ty, tt, repetition, recursion, hygiene, stringify!, concat!, dbg!, derive, procedural macro, attribute macro, syn, quote, cargo expand',
    summary='macro_rules!, fragments, repetition, hygiene, derive.',
    keywords=['macro', 'macro_rules', 'derive', 'procedural', 'hygiene'],
    recap='<p>Macros run while compiling and write Rust for you. macro_rules! matches patterns and repeats, and procedural macros like derive generate whole impls.</p>',
    added='2026-12-03')
