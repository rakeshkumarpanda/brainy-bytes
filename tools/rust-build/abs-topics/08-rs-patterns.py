# Building abstractions 2.8: patterns in depth. Follows The Rust Programming Language chapter 19 (all the places
# patterns can be used: match, if let with else if and else, while let, for, let, function parameters; refutable and
# irrefutable patterns with E0005; pattern syntax: literals, named variables and shadowing in match, multiple
# patterns, ranges, destructuring structs, enums, nested structs and enums, structs and tuples; ignoring with _, _x and
# .., match guards, @ bindings), the Rust Reference on slice patterns and binding modes (ref, ref mut, default
# binding modes). Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-patterns')
K = RKit()

K.code('places', r'''
fn print_coordinates(&(x, y): &(i32, i32)) {       // a pattern in a parameter
    println!("Current location: ({x}, {y})");
}

fn main() {
    let (a, b, c) = (1, 2, 3);                      // let takes a pattern
    println!("{a} {b} {c}");

    let favorite_color: Option<&str> = None;
    let is_tuesday = false;
    let age: Result<u8, _> = "34".parse();
    if let Some(color) = favorite_color {
        println!("Using your favorite color, {color}, as the background");
    } else if is_tuesday {
        println!("Tuesday is green day!");
    } else if let Ok(age) = age {
        if age > 30 { println!("Using purple as the background color"); }
        else { println!("Using orange as the background color"); }
    } else {
        println!("Using blue as the background color");
    }

    let mut stack = vec![1, 2, 3];
    while let Some(top) = stack.pop() {             // loop while the pattern fits
        print!("{top} ");
    }
    println!();

    for (index, value) in ['a', 'b', 'c'].iter().enumerate() {
        print!("{value} is at index {index}, ");
    }
    println!();
    print_coordinates(&(3, 5));
}
''')

K.code('refutable', r'''
fn main() {
    let some_option_value: Option<i32> = None;
    let Some(x) = some_option_value;
}
''', fail=True)

K.code('destruct', r'''
struct Point {
    x: i32,
    y: i32,
}

enum Color {
    Rgb(i32, i32, i32),
    Hsv(i32, i32, i32),
}

enum Message {
    Quit,
    Move { x: i32, y: i32 },
    Write(String),
    ChangeColor(Color),
}

fn main() {
    let p = Point { x: 0, y: 7 };
    let Point { x: a, y: b } = p;                   // rename while destructuring
    let Point { x, y } = p;                         // shorthand
    println!("a={a} b={b} x={x} y={y}");

    match p {
        Point { x, y: 0 } => println!("On the x axis at {x}"),
        Point { x: 0, y } => println!("On the y axis at {y}"),
        Point { x, y } => println!("On neither axis: ({x}, {y})"),
    }

    let msgs = [
        Message::ChangeColor(Color::Hsv(0, 160, 255)),
        Message::ChangeColor(Color::Rgb(255, 0, 0)),
        Message::Move { x: 1, y: 2 },
        Message::Write(String::from("hi")),
        Message::Quit,
    ];
    for msg in &msgs {
        match msg {
            Message::ChangeColor(Color::Rgb(r, g, b)) => println!("rgb {r} {g} {b}"),
            Message::ChangeColor(Color::Hsv(h, s, v)) => println!("hsv {h} {s} {v}"),
            Message::Move { x, y } => println!("move {x},{y}"),
            Message::Write(t) => println!("text {t}"),
            Message::Quit => println!("quit"),
        }
    }
    let ((feet, inches), Point { x, y }) = ((3, 10), Point { x: 3, y: -10 });
    println!("{feet}ft {inches}in at ({x}, {y})");
}
''')

K.code('ignore', r'''
fn main() {
    let numbers = (2, 4, 8, 16, 32);
    match numbers {
        (first, _, third, _, fifth) => println!("Some numbers: {first}, {third}, {fifth}"),
    }
    match numbers {
        (first, .., last) => println!("first {first}, last {last}"),
    }

    let mut setting_value = Some(5);
    let new_setting_value = Some(10);
    match (setting_value, new_setting_value) {
        (Some(_), Some(_)) => println!("Can't overwrite an existing customized value"),
        _ => setting_value = new_setting_value,
    }
    println!("setting is {setting_value:?}");

    let _unused = 42;                               // _name: no unused warning, still binds
    let s = Some(String::from("Hello!"));
    if let Some(_) = s {                            // _ alone does not move s
        println!("found a string");
    }
    println!("{s:?}");
}
''')

K.code('guards', r'''
enum Message {
    Hello { id: i32 },
}

fn main() {
    let num = Some(4);
    match num {
        Some(x) if x % 2 == 0 => println!("The number {x} is even"),
        Some(x) => println!("The number {x} is odd"),
        None => (),
    }

    let x = 4;
    let y = false;
    match x {
        4 | 5 | 6 if y => println!("yes"),          // the guard applies to all of 4 | 5 | 6
        _ => println!("no"),
    }

    for id in [5, 11, 20] {
        let msg = Message::Hello { id };
        match msg {
            Message::Hello { id: id_variable @ 3..=7 } => println!("Found an id in range: {id_variable}"),
            Message::Hello { id: 10..=12 } => println!("Found an id in another range"),
            Message::Hello { id } => println!("Found some other id: {id}"),
        }
    }
}
''')

K.code('slices', r'''
fn describe(v: &[i32]) -> String {
    match v {
        [] => String::from("empty"),
        [one] => format!("just {one}"),
        [first, second] => format!("a pair: {first} and {second}"),
        [first, .., last] => format!("{} items from {first} to {last}", v.len()),
    }
}

fn main() {
    for v in [vec![], vec![7], vec![1, 2], vec![3, 1, 4, 1, 5]] {
        println!("{}", describe(&v));
    }
    if let [head, tail @ ..] = [10, 20, 30].as_slice() {
        println!("head {head}, tail {tail:?}");
    }
    let mut pair = (String::from("left"), 0);
    let (ref name, ref mut count) = pair;           // borrow parts instead of moving them
    *count += 1;
    println!("{name} {count}");
    println!("{pair:?}");
    pair.1 += 1;
}
''')

K.lesson('places', 'Everywhere patterns appear', f'''
{talk('You have used patterns since the first chapter, often without noticing. A pattern describes the shape of a value and can pull out its parts. match arms are patterns. if let and while let use them. A for loop over enumerate uses one to split index and value. Even let x equals 5 is a pattern: x matches anything and binds it. Function parameters are patterns too.')}
{run('places')}
{table(['Place', 'Example'], [
    ['match arms', '<code>match v {{ Some(x) =&gt; .., None =&gt; .. }}</code>'],
    ['if let / else if let', '<code>if let Some(c) = colour {{ .. }}</code>'],
    ['while let', '<code>while let Some(top) = stack.pop() {{ .. }}</code>'],
    ['for', '<code>for (i, v) in list.iter().enumerate()</code>'],
    ['let', '<code>let (a, b, c) = (1, 2, 3);</code>'],
    ['Parameters', '<code>fn f(&amp;(x, y): &amp;(i32, i32))</code>'],
])}
''', kw=['pattern', 'while let', 'if let', 'for pattern', 'let pattern', 'parameter pattern'])

K.lesson('refutable', 'Refutable and irrefutable patterns', f'''
{talk('Some patterns always match, like a plain name x. They are called irrefutable. Others can fail, like Some of x, which does not match None. They are refutable. let, for and function parameters need patterns that always match, because there is no other branch to go to. if let, while let and match arms accept patterns that may fail. Using a refutable pattern in a plain let is an error, and the compiler suggests let else.')}
{run('refutable')}
{compiler('error E0005: refutable pattern in local binding. The note says the pattern None is not covered, and the help suggests <code>let Some(x) = some_option_value else {{ todo!() }};</code>.')}
''', kw=['refutable', 'irrefutable', 'E0005', 'let else'])

K.lesson('destruct', 'Destructuring structs, enums and tuples', f'''
{talk('Destructuring means taking a value apart into its pieces in one step. For a struct you name the fields, and you can rename them or use the shorthand. Literal values in a pattern act as tests, so Point with y colon 0 only matches points on the x axis. Patterns nest as deep as the data, so one arm can reach into an enum inside another enum.')}
{viz('rspat')}
{run('destruct')}
''', kw=['destructuring', 'struct pattern', 'enum pattern', 'nested pattern', 'tuple pattern'])

K.lesson('ignore', 'Ignoring parts: _, _name and ..', f'''
{talk('Often you only care about some of the pieces. An underscore ignores one value and never binds it, so it does not move anything. A name that starts with an underscore, like underscore unused, still binds the value but tells the compiler not to warn that it is unused. Two dots ignore all remaining parts, such as the middle of a tuple or the other fields of a struct.')}
{run('ignore')}
{versus('Three ways to ignore', ['Pattern', 'Binds?', 'Moves the value?', 'Use for'], [
    ['_', 'No', 'No', 'A part you do not need'],
    ['_name', 'Yes', 'Yes, if not Copy', 'A value you keep but do not use yet'],
    ['..', 'No', 'No', 'All the remaining fields or items'],
], 'if let Some(_) = s keeps s usable, but if let Some(_s) = s would move the String into _s.')}
''', kw=['_', 'underscore', '_name', '..', 'ignore pattern', 'rest pattern'])

K.lesson('guards', 'Match guards and @ bindings', f'''
{talk('A match guard is an extra if after a pattern, for conditions that a pattern alone cannot say, like whether a number is even. When an arm has several patterns joined with a bar, the guard covers all of them. The at sign lets you test a value against a pattern and keep it in a name at the same time, like checking that an id is between 3 and 7 and still using that id.')}
{run('guards')}
{note('In <code>4 | 5 | 6 if y</code> the guard is checked for every alternative, so it reads as (4 or 5 or 6) and y, never as 4 or 5 or (6 and y).', 'exam')}
''', kw=['match guard', 'if guard', '@ binding', 'id_variable', 'or pattern with guard'])

K.lesson('slices', 'Slice patterns and binding modes', f'''
{talk('Patterns can also take a slice apart by its shape: empty, one item, two items, or first and last with anything between. tail at dot dot binds the rest as a smaller slice. When you match on a reference, Rust binds the parts as references automatically, which is called default binding mode. The older keywords ref and ref mut ask for a borrow explicitly, which is handy in a let.')}
{run('slices')}
{ladder(
    '<p>A pattern describes the shape of a value and can pull out its parts. match, if let, while let, for, let and parameters all use patterns.</p>',
    '<p>let needs irrefutable patterns. Destructure structs, enums and tuples, at any depth. Ignore with _, _name and ...</p>',
    '<p>Guards add conditions. @ binds while testing. Slice patterns match by length. Matching on a reference binds by reference.</p>',
    '<p>The compiler checks exhaustiveness and unreachable arms across nested patterns, slices and ranges. Default binding modes (match ergonomics) were added in edition 2018, and edition 2024 tightened the rules for mixing them with explicit ref and &amp;.</p>')}
''', kw=['slice pattern', '[first, .., last]', 'tail @ ..', 'ref', 'ref mut', 'binding mode', 'match ergonomics'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Patterns</b> appear in match, if let, while let, for, let and function parameters.',
    '<b>Irrefutable</b> patterns always match (let, for, parameters). <b>Refutable</b> ones need if let, match or let else (E0005).',
    '<b>Destructure</b> structs, enums, tuples and nested values. Literals in patterns act as tests.',
    '<b>Ignore</b> with _ (no bind), _name (binds, no warning) and .. (the rest).',
    '<b>Guards</b> add if conditions, <b>@</b> binds a tested value, <b>slice patterns</b> match by shape.'],
    'Memory and concurrency 3.1: smart pointers like Box, Rc and RefCell.')}
{files('Three tasks: classify a point, sum a nested enum, and describe a slice by its shape.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Is <code>let (a, b) = (1, 2);</code> using a pattern?', ['No', 'Yes, (a, b) is a tuple pattern', 'Only in match', 'Only with mut'], 1, 'let takes patterns.', 'So do for loops.')
K.quiz('e', 'What does _ do in a pattern?', ['Binds the value to _', 'Matches anything and ignores it', 'Matches zero', 'Ends the match'], 1, 'Wildcard.', 'It does not move the value.')
K.quiz('e', 'Which loop runs while a pattern keeps matching?', ['for', 'while let', 'loop', 'if let'], 1, 'while let.', 'Popping a stack is the classic use.')
K.quiz('m', 'Why is <code>let Some(x) = opt;</code> an error?', ['Some is private', 'The pattern is refutable, None is not covered (E0005)', 'x is unused', 'opt is not mut'], 1, 'let needs irrefutable.', 'Use let else or if let.')
K.quiz('m', 'What does <code>Point { x, y: 0 }</code> match?', ['Every point', 'Points with y equal to 0, binding x', 'Points with x equal to 0', 'Nothing'], 1, 'Literal as a test.', 'x is bound, y is checked.')
K.quiz('m', 'What does .. mean in <code>(first, .., last)</code>?', ['A range', 'Ignore all the items in between', 'Two items', 'An error'], 1, 'The rest.', 'It can appear once per tuple.')
K.quiz('m', 'What is the difference between _ and _name?', ['None', '_name binds (and may move) the value, _ does not bind at all', '_ binds, _name does not', '_name is an error'], 1, 'Binding.', 'Matters for String values.')
K.quiz('h', 'In <code>4 | 5 | 6 if y</code>, when does the arm match?', ['x is 4 or 5, or 6 and y', 'x is 4, 5 or 6, and y is true', 'Only when y', 'Never'], 1, 'Guard covers all.', 'Precedence groups the or first.')
K.quiz('h', 'What does <code>id_variable @ 3..=7</code> do?', ['Copies 3 to 7', 'Tests id is in 3 to 7 and binds it to id_variable', 'Creates a range', 'Nothing'], 1, '@ binding.', 'Test and keep.')
K.quiz('h', 'Which pattern matches a slice of exactly two items?', ['[..]', '[a, b]', '[a, ..]', '(a, b)'], 1, 'Two names, no rest.', '[a, ..] matches one or more.')
K.quiz('x', 'Matching <code>&amp;Some(String)</code> with <code>Some(s)</code>, what type does s get?', ['String', '&amp;String, through default binding modes', 'Option', 'An error'], 1, 'Match ergonomics.', 'Nothing is moved out of the reference.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'numbers = (2, 4, 8, 16, 32). (first, _, third, _, fifth) binds first + third + fifth to what sum?', '42', 'Positions 1, 3, 5.', ['2, 8 and 32.', '2 + 8 + 32.', eq('42')], check=42)
K.calc('e', 'while let Some(top) = stack.pop() on [1, 2, 3]: what is printed first?', '3', 'pop takes from the end.', ['The last item comes out first.', 'Then 2, then 1.', eq('3')], check=3)
K.calc('m', 'In the guards example, ids 5, 11, 20. How many hit the arm <code>id_variable @ 3..=7</code>?', '1', 'Only one is 3 to 7.', ['5 fits.', '11 and 20 do not.', eq('1')], check=1)
K.calc('m', 'describe(&amp;[3, 1, 4, 1, 5]) says "N items from 3 to 5". What is N?', '5', 'Its length.', ['The [first, .., last] arm.', 'v.len() is 5.', eq('5')], check=5)
K.calc('h', 'On the rspat map (x and y from -5 to 5), how many points does <code>Point { x: 0, y }</code> cover if no earlier arm took them?', '11', 'A whole column.', ['x is fixed at 0.', 'y takes 11 values from -5 to 5.', eq('11 points')], check=11)
K.calc('h', 'How many points on that same 11 by 11 grid lie on the diagonal x == y?', '11', 'One per x.', ['For each x there is exactly one y.', '11 values of x.', eq('11 points')], check=11)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('where', 'e', 'Classify a point',
         '<p>Write <code>place(x: i32, y: i32) -&gt; &amp;\'static str</code> with one match on the tuple (x, y): "origin", "x axis" (y is 0), "y axis" (x is 0), or "plane".</p>',
         '''
fn place(x: i32, y: i32) -> &'static str {
    todo!()
}
''', [('place(0, 0)', '"origin"'), ('place(3, 0)', '"x axis"'), ('place(0, -2)', '"y axis"'), ('place(1, 1)', '"plane"')],
         '''
fn place(x: i32, y: i32) -> &'static str {
    match (x, y) {
        (0, 0) => "origin",
        (_, 0) => "x axis",
        (0, _) => "y axis",
        _ => "plane",
    }
}
''', 'Match on the tuple <code>(x, y)</code>, with (0, 0) first.', '<p>Order matters: (0, 0) also fits (_, 0), so the origin arm must come first.</p>')
K.assign('nested', 'm', 'Sum a nested enum',
         '<p>Write <code>value(c: &amp;Coin) -&gt; u32</code>. Single(n) is worth n. Bag(a, b) is worth a + b. Gift(inner) is worth double the inner coin’s value, using a nested pattern for Gift(Single(n)) and recursion otherwise.</p>',
         '''
enum Coin {
    Single(u32),
    Bag(u32, u32),
    Gift(Box<Coin>),
}

fn value(c: &Coin) -> u32 {
    todo!()
}
''', [('value(&Coin::Single(5))', '5'), ('value(&Coin::Bag(2, 3))', '5'), ('value(&Coin::Gift(Box::new(Coin::Bag(1, 1))))', '4')],
         '''
enum Coin {
    Single(u32),
    Bag(u32, u32),
    Gift(Box<Coin>),
}

fn value(c: &Coin) -> u32 {
    match c {
        Coin::Single(n) => *n,
        Coin::Bag(a, b) => a + b,
        Coin::Gift(inner) => 2 * value(inner),
    }
}
''', 'For Gift, call value on the inner coin and double it.', '<p>Box&lt;Coin&gt; lets an enum contain itself. The next section explains why the Box is needed.</p>')
K.assign('shape', 'h', 'Describe by shape',
         '<p>Write <code>shape(v: &amp;[i32]) -&gt; String</code> with slice patterns: "none" for empty, "one N", "starts with 0" when the first item is 0 and there are more, otherwise "ends with N".</p>',
         '''
fn shape(v: &[i32]) -> String {
    todo!()
}
''', [('shape(&[])', '"none"'), ('shape(&[9])', '"one 9"'), ('shape(&[0, 5, 6])', '"starts with 0"'), ('shape(&[4, 7])', '"ends with 7"')],
         '''
fn shape(v: &[i32]) -> String {
    match v {
        [] => String::from("none"),
        [one] => format!("one {one}"),
        [0, ..] => String::from("starts with 0"),
        [.., last] => format!("ends with {last}"),
    }
}
''', 'A literal can sit inside a slice pattern: <code>[0, ..]</code>.', '<p>[.., last] would also match a single item, but [one] comes first, so order decides.</p>')

K.must('Places', 'match, if let, while let, for, let and parameters all take patterns.')
K.must('Refutable', 'let, for and parameters need patterns that always match. Others use if let, match or let else (E0005).')
K.must('Destructure', 'Take structs, enums and tuples apart at any depth. Literals in patterns test values.')
K.must('Ignore', '_ ignores without binding, _name binds without a warning, .. skips the rest.')
K.must('Guards and @', 'if adds a condition to an arm. name @ pattern tests and binds. Slice patterns match by length.')

T = K.topic(
    slug='rs-patterns', topic='rs-patterns', step=(3, 'Iterators, tests and patterns', 'rs-a3', 'Process data with iterator chains, prove code works with tests, and master patterns.', 'Intermediate'),
    title='Patterns in depth', short='Patterns', badge='2.8', minutes=45,
    lead='Every place patterns appear, refutable versus irrefutable, destructuring structs, enums and tuples, ignoring parts, match guards, @ bindings, slice patterns and binding modes.',
    desc='Rust patterns, match, if let, while let, for, let, function parameters, refutable irrefutable E0005, destructuring struct enum tuple nested, _, _name, .., match guard, @ binding, slice patterns, ref, ref mut, default binding modes, match ergonomics',
    summary='Pattern places, refutability, destructuring, ignoring, guards, @ and slice patterns.',
    keywords=['pattern', 'destructure', 'guard', '@', 'slice pattern', 'while let'],
    recap='<p>Patterns describe the shape of values and pull out their parts. They appear in match, let, loops and parameters, with guards, @ bindings and slice shapes for finer control.</p>',
    added='2026-12-03')
