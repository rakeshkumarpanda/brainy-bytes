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
<h3>The stamp in the office</h3>
<p>In an office somebody writes the same three lines under each letter: name, department, telephone number. After the fiftieth letter they have a stamp made. The stamp does not write the letter. It only puts the same text on the paper every time, and faster than by hand.</p>
<p>A macro is such a stamp. It writes code. When you type <code>println!("hi")</code>, what is compiled is not what you see, but several lines that the stamp has put there. You recognise it by the exclamation mark.</p>
<p>The difference from a function is the moment. A function works while the program is running. A macro works before, while the program is being built. In the finished program there is no stamp any more, only what was stamped.</p>
{versus('Functions or macros', ['', 'Function', 'Macro'], [
    ['Runs', 'When the program runs', 'When the program compiles'],
    ['Number of arguments', 'Fixed', 'Any, it matches patterns'],
    ['Can create new items', 'No', 'Yes: functions, structs, impls'],
    ['Error messages', 'Clear', 'Can be harder to read'],
    ['Rule of thumb', 'Use first', 'Use when a function cannot do the job'],
], 'println! is a macro because it checks the format string against the arguments while compiling.')}
<h3>Three things that a function cannot do</h3>
<p><code>println!</code> takes one, two or ten things. A function in Rust always has a fixed number. <code>#[derive(Debug)]</code> writes a whole piece of program for your struct. A function cannot write any program. And <code>assert_eq!(a, b)</code> can say in the message what you wrote in the code. A function only gets the values and no longer knows what they were called.</p>
<p>If you need none of these three things, take a function. It is easier to read, its errors are clearer, and the editor understands it better.</p>
{scene('Checked SQL and JSON without hand written code', '<p>The sqlx library has a query! macro that connects to your development database while compiling and checks that the SQL is valid and that the column types match your Rust variables, so a typo in a column name is a compile error, not a crash at night. serde’s derive macro writes all the code to turn a struct into JSON and back. Both save thousands of lines that people used to write by hand.</p>')}
<h3>Where do macros live and how do you call them</h3>
<p>A macro may be called with round, square or curly brackets. <code>vec![1, 2]</code> and <code>vec!(1, 2)</code> are the same. By habit one takes square ones for lists, round ones for what looks like a function and curly ones for whole blocks. The editor and <code>cargo fmt</code> keep to this.</p>
<p>A <code>macro_rules!</code> only applies from the line on in which it stands. This surprises many, since functions can be called before they come. So put it at the top. If it is to be visible in other packages too, write <code>#[macro_export]</code> above it. Then it lies at the very top of your package, no matter in which module you wrote it.</p>
''', kw=['macro', 'macros', 'println!', 'vec!', 'compile time', 'sqlx', 'serde derive'])

K.lesson('rules', 'macro_rules!: matching patterns', f'''
<h3>The form with gaps</h3>
<p>In an insurance office there are forms in which it says: &ldquo;I, [name], residing in [place], hereby cancel.&rdquo; If your letter fits this pattern, it can be processed. If something is in the wrong place, it comes back.</p>
<p><code>macro_rules!</code> describes such forms. On the left is the pattern with gaps, on the right what is to come of it. If there are several rules, they are tried from top to bottom, as with <code>match</code>. Only that here it is not values that are compared but pieces of code.</p>
{run('hello')}
<h3>Two rules, three calls</h3>
<p><code>greet!()</code> fits the first rule. <code>greet!("Asha")</code> fits the second, and what stands in the brackets gets the name <code>$name</code>. The third call passes a whole calculation, a text plus a further one. It also fits, since it is an expression, and <code>expr</code> asks for that.</p>
<p>A gap has a name with a dollar sign and behind the colon a kind. The kind says what may stand there.</p>
{run('frags')}
<h3>A macro writes functions</h3>
<p><code>getter!(max_players, u8, 4)</code> gets a name, a type and a value, and out of these a function <code>max_players()</code> arises that you can call afterwards. If you have twenty of those, twenty lines remain instead of sixty.</p>
<p><code>show!</code> uses <code>stringify!</code>. This makes a text out of the code itself, without calculating it. That is why the output says <code>2 + 3 * 4 = 14</code>. For looking for mistakes this is very handy, and there is something ready made for it, <code>dbg!</code>.</p>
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
<h3>When no form fits</h3>
<p>The pattern wants a comma, and there is a semicolon. The compiler shows both places, where it got stuck and what it was looking for. With your own macros it is worth thinking of the people who will make mistakes. As a last rule you can write one that catches everything and explains with <code>compile_error!("write pair!(a, b)")</code> how it is meant. That costs two lines and saves others half an hour.</p>
<h3>Why the kinds matter</h3>
<p>You may wonder why one has to say <code>expr</code> or <code>ident</code> at all. There are two reasons.</p>
<p>The first one is that the compiler must know where a piece ends. In <code>pair!(a + b, c)</code> the comma could be anywhere. With <code>expr</code> it reads as far as an expression goes, thus to the comma. The second is safety. If <code>$e</code> is <code>2 + 3</code> and you write <code>$e * 10</code>, then in some languages 2 + 3 * 10 comes out of it, that is 32. In Rust <code>$e</code> remains one piece as if it stood in brackets, and it is 50.</p>
<p>If nothing else fits, take <code>tt</code>. It matches any single piece, a word, a sign or a whole pair of brackets with content. With this you can build almost anything, and it is correspondingly hard to read.</p>
''', kw=['macro_rules!', 'fragment specifier', 'expr', 'ident', 'ty', 'tt', 'stringify!', 'no rules expected'])

K.lesson('repeat', 'Repetition and recursion', f'''
<h3>The guest list</h3>
<p>On a guest list it does not say in advance how many will come. There is one line, and you may fill it in as many times as you like, separated by commas.</p>
<p>In a macro this is written as <code>$( ... ),*</code>. In the brackets is what is repeated. After it comes the separator, and at the end how many times: <code>*</code> for none or any number, <code>+</code> for at least one, <code>?</code> for none or one.</p>
{run('myvec')}
<h3>Building vec! yourself</h3>
<p>Here <code>vec!</code> is rebuilt. On the left stands: any number of expressions, separated by commas, and in the end perhaps one more comma. On the right <code>v.push($x)</code> is in the same kind of brackets, and that line is written as often as there were expressions.</p>
<p>With three numbers three lines arise. With none there is none, and out comes an empty list. In the third call there is a comma after the last colour, and <code>$(,)?</code> allows it.</p>
{viz('rsmacro')}
<h3>Seeing the lines being created</h3>
<p>In the animation you type what is in the brackets, and see what the compiler makes of it. Notice that <code>2 + 3</code> remains one piece. It is captured as a whole expression and is not torn apart.</p>
<p>Now switch off the trailing comma in the pattern, and enter <code>"red", "green",</code>. After the last comma another expression is expected, but nothing comes. In the real language the stamp would return the form.</p>
{run('recursive')}
{steps('How max_of!(4, 9, 2) expands', [
    'The first rule needs exactly one expression, so it does not match. The second rule takes $x = 4 and $rest = 9, 2.',
    'It writes: let a = 4, let b = max_of!(9, 2), then pick the bigger.',
    'max_of!(9, 2) expands the same way, with b = max_of!(2).',
    'max_of!(2) matches the first rule and becomes just 2.',
    'The finished code compares 2, 9 and 4, and the answer is 9. All of this happened during compiling.'])}
<h3>A macro that calls itself</h3>
<p><code>max_of!</code> takes the first one and compares it with the largest of the rest. For the rest it calls itself, until only one is left. With 4, 9, 2 and 7 the answer is 9.</p>
<p>The compiler carries out these calls while building. There is a limit, 128 levels by default, so that nobody hangs it up by accident. A macro for a list of 500 things should therefore be built with a repetition and not with a call to itself.</p>
<h3>A table in one line</h3>
<p>A common use is a small table. You want to have a list with codes and texts and at the same time a function that looks up the text. With a repetition over pairs, <code>$( $code:literal =&gt; $text:literal ),*</code>, you can write <code>codes! {{ 200 =&gt; "ok", 404 =&gt; "not found" }}</code>, and out of it a whole <code>match</code> arises.</p>
<p>The benefit is that both cannot diverge. Without the macro the list would be in one place and the function in another, and at some point there would be a code in the one that is missing in the other. This is the best reason for a macro: not to type less, but to have one source from which several things arise.</p>
''', kw=['repetition', '$( ),*', 'recursion', 'vec!', 'my_vec', 'count', 'trailing comma'])

K.lesson('hygiene', 'Hygiene and common traps', f'''
<h3>Two people called Maria</h3>
<p>In a play Maria comes on stage, and in the audience there is a Maria as well. When somebody calls her name on stage, the one in the audience does not stand up. Everyone understands which one is meant.</p>
<p>In some languages macros are not so clever. If the stamp creates a variable <code>x</code> and you have one of your own with that name, then one overwrites the other. Rust keeps them apart. This is called hygiene.</p>
{run('hygiene')}
<h3>The correct and the nasty part</h3>
<p>In the first line <code>double_it!(x)</code> gives 20. Your <code>x</code> is 10, and the one inside the macro is 2. Both are called the same and do not get in each other&rsquo;s way.</p>
<p>Then comes the nasty part. <code>bad_square!(next())</code> gives 9, and that looks right. But <code>next()</code> was called twice. The stamp has simply written what you gave it twice: <code>next() * next()</code>. If this were a function that withdraws money, it would have been withdrawn twice.</p>
<p>The remedy is always the same. In the macro, put the value into a variable first, <code>let v = $e;</code>, and then use this one.</p>
{table(['Trap', 'Fix'], [
    ['Argument used twice runs twice', 'Bind it once: <code>let v = $e</code>'],
    ['Template has several statements', 'Wrap the template in double braces so it is one block'],
    ['Macro used before it is defined', 'macro_rules! must appear above its use, or use #[macro_export]'],
    ['Hard to see what was generated', 'Install <code>cargo install cargo-expand</code> and run <code>cargo expand</code>'],
])}
<h3>Seeing what was stamped</h3>
<p>If a macro does something strange, do not guess. <code>cargo expand</code> shows your program after all the stamps have been put on it. Try it once with a file with three lines and <code>#[derive(Debug)]</code>. It is surprising how much appears. After that you will no longer be surprised that programs with many macros take longer to build.</p>
<h3>How to build one step by step</h3>
<p>Do not begin with the macro. First write by hand, for one case, exactly what is to come out, and make it work. Then copy it for a second case, and mark what is different. Only these places become gaps. After that you put the rest unchanged on the right hand side.</p>
<p>This way you know that the template is right before a stamp comes into play. Whoever begins with the stamp has two problems at once: wrong code and a wrong pattern, and the messages mix both together.</p>
''', kw=['hygiene', 'side effects', 'cargo expand', 'macro_export', 'double evaluation'])

K.lesson('proc', 'Derive and procedural macros', f'''
<h3>The stamp that can read</h3>
<p>A simple stamp fits a gap and puts something down. There are also machines that read a whole form, look at every line and write a suitable letter for it. These are the procedural macros. They are small programs of their own that run inside the compiler: code goes in, code comes out.</p>
<p>You are using three kinds of them. With <code>derive</code> something is written for your struct. With an attribute like <code>#[tokio::main]</code> a function is rebuilt. And some look like an ordinary macro, such as <code>sqlx::query!</code>, which asks the database while the program is being built.</p>
{run('builtin')}
<h3>Four abilities from one line</h3>
<p><code>#[derive(Debug, Clone, PartialEq, Default)]</code> writes four pieces of program. <code>Default</code> puts 0, <code>false</code> and an empty text into the boxes. <code>Clone</code> makes a copy. <code>Debug</code> prints it. <code>PartialEq</code> compares, and since the volume is now 7 and not 0, both are no longer equal.</p>
<p>By hand that would be about 30 lines, and at every new box you would have to remember four places. This is exactly what stamps are for: repeated, boring, and dangerous if you forget something.</p>
<p>The rest are small helpers. <code>concat!</code> glues texts together while building. <code>line!</code> and <code>file!</code> know where they stand. <code>dbg!</code> prints the expression with its value and gives it back, 14, so that you can put it in the middle of a calculation. The total is then 15.</p>
{table(['Kind', 'Looks like', 'Famous examples'], [
    ['Derive', '<code>#[derive(Serialize)]</code> on a struct or enum', 'serde, thiserror, clap::Parser'],
    ['Attribute', '<code>#[tokio::main]</code>, <code>#[get("/")]</code>', 'tokio, axum and actix routes, tracing instrument'],
    ['Function like', '<code>sqlx::query!("...")</code>', 'sqlx, html! in Yew'],
])}
{deep('What a derive macro writes', '<p>For <code>#[derive(PartialEq)]</code> on Settings the compiler writes <code>impl PartialEq for Settings</code> with an eq method that compares volume, then dark_mode, then name. A custom derive receives the struct as tokens, syn turns them into a tree, your code walks the fields, and quote builds the impl. Running cargo expand shows the generated code. Procedural macros run inside the compiler, so a slow one makes every build slow, which is one reason serde_derive and syn are among the most optimised crates.</p>')}
<h3>What it costs</h3>
<p>At run time nothing. When building, quite a lot. A program with 40 structs, each with <code>Serialize</code> and <code>Deserialize</code>, quickly contains 10,000 additional lines that you never see. All of these have to be compiled. If the building gets slow, look at where a <code>derive</code> stands that nobody uses.</p>
<h3>Safety with stamps by strangers</h3>
<p>A procedural macro is a program that runs on your computer while you are building, with your rights. It can read files and use the network. For most packages this is no problem, since thousands of people use them. But it is a good reason not to add an unknown macro package because of a line that you could have written yourself.</p>
<p>The same applies to <code>build.rs</code>, a small program that some packages run before building. When you check a new package, look at these two places first.</p>
<h3>Should I write one</h3>
<p>Try it in this order. Can a function do it. Can a function with an open type do it. Can a trait with a ready made method do it. If after that you still write the same five lines in ten places, and only names or types differ, then a <code>macro_rules!</code> is right. You only need a procedural one if you want to read through the boxes of a struct. How this is done is the subject of the next chapter.</p>
<p>And think of the reader. A macro is a small language that only you know. Whoever reads <code>getter!(max_players, u8, 4)</code> has to go and look at what it does. With three uses this is a loss, and with thirty a gain.</p>
<h3>A second example: the herbarium in Tartu</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Kadri works in the plant collection of a museum in Tartu in Estonia. There is a program for the labels. For each kind of plant there is a struct with name, family, place where it was found and date. And for each one a function that prints the label and one that checks whether all of it is filled in.</p>
<p>With mosses, lichens, ferns, grasses and trees that is five times nearly the same thing. When the tax number of the museum has to go on the label, it is entered in four places. The fifth, the ferns, is forgotten for two years.</p>
<p>Kadri first tries a trait with a ready made method. For printing that works well: each kind only says its name and its family, and the label comes from one place. So no macro is needed for this.</p>
<p>The check is different. Here every box has to be looked at, and each kind has different ones. A lichen has the kind of stone, a moss has the moisture. After some thought there is a <code>macro_rules!</code> with a list: <code>checked!(Lichen {{ name, family, place, stone }})</code>. It writes the struct and at the same time a function <code>missing()</code> that goes through every box and collects the names of the empty ones.</p>
<p>The names come from <code>stringify!</code>, and so the message says &ldquo;stone&rdquo; and not &ldquo;box 4&rdquo;. When a further box is added, it is entered in one place, and check, struct and message follow.</p>
<p>A colleague asks why this is not simply a list of texts. A good question. With a list of texts one could write &ldquo;sotne&rdquo;, and nobody would notice. With the macro the compiler notices.</p>
<p>There is one drawback. A student looks for the definition of <code>Lichen</code> and does not find it for a quarter of an hour, because nowhere does it say <code>struct Lichen</code>. Since then there have been three lines of comment above the macro with an example of what it makes.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Macros end with !, run while compiling and write code for you. println! and vec! are macros.</p>',
    '<p>macro_rules! matches patterns with fragments like expr, ident and ty, and repeats with $( ),*.</p>',
    '<p>Macros can recurse. They are hygienic, but an argument used twice runs twice. cargo expand shows the output.</p>',
    '<p>Procedural macros (derive, attribute, function like) live in a proc-macro crate and use syn and quote. Prefer functions and generics first, macros when they truly remove repetition.</p>')}
<h3>A wrong belief: macros are for experts, so good code has many</h3>
<p>Look into a well known library and count. Most have between none and five macros of their own. What you use a lot are other people&rsquo;s, and they are widely known: <code>println!</code>, <code>vec!</code>, <code>derive</code>.</p>
<p>A macro takes repetition away from you and gives you a riddle in return. The exchange is worth it if the riddle is solved once and the repetition would come back every week.</p>
''', kw=['procedural macro', 'derive', 'attribute macro', 'proc-macro', 'syn', 'quote', 'TokenStream', 'dbg!'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: find a text that you write again and again in almost the same way, a greeting, an invoice, a message that you are late. Mark what always stays the same and what changes. Then write next to each gap what kind of thing may stand there: a name, a time, a list. With this you have written the left side of a macro.</p>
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
