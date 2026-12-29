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
<h3>The sorting board for screws</h3>
<p>In a workshop there is a board with holes in it. A round hole for the round ones, a slot for the flat ones, a deep one for the long ones. You hold a screw against it, and it either fits or it does not. If it fits, it lies there properly, and you can take hold of its head at once.</p>
<p>A pattern in Rust is such a hole. It describes a shape. If the value has this shape, then it fits, and at the same time its parts get names, so that you can take hold of them. This double thing, checking and unpacking in one movement, is the whole idea.</p>
<p>You have been using patterns since the first chapter. Here you will see that they turn up in many more places than only in <code>match</code>.</p>
{run('places')}
<h3>Six places in one program</h3>
<p><code>let (a, b, c) = (1, 2, 3)</code> takes three values out in one go. So with <code>let</code> there is always a pattern on the left. <code>let x = 5</code> is only the simplest one, a hole that everything fits through.</p>
<p>Then comes a chain of questions. Is there a favourite colour. No. Is it Tuesday. No. Can the age be read as a number. &ldquo;34&rdquo; can, and it is more than 30, so purple. In such a chain each link may look at something completely different. With <code>match</code> that is not possible, for there everything is about the same value.</p>
<p><code>while let</code> takes from the pile until nothing is there any more: 3, 2, 1. The <code>for</code> loop unpacks a pair each time, the number and the letter. And the last function has the pattern directly in the brackets of its inputs.</p>
{table(['Place', 'Example'], [
    ['match arms', '<code>match v {{ Some(x) =&gt; .., None =&gt; .. }}</code>'],
    ['if let / else if let', '<code>if let Some(c) = colour {{ .. }}</code>'],
    ['while let', '<code>while let Some(top) = stack.pop() {{ .. }}</code>'],
    ['for', '<code>for (i, v) in list.iter().enumerate()</code>'],
    ['let', '<code>let (a, b, c) = (1, 2, 3);</code>'],
    ['Parameters', '<code>fn f(&amp;(x, y): &amp;(i32, i32))</code>'],
])}
<h3>Why this makes programs shorter</h3>
<p>Without patterns you first ask what it is and then fetch the parts out one by one. <code>if point.x == 0 {{ let y = point.y; ... }}</code>. With two values this is still fine. With an order that has a customer that has an address, three lines of fetching come before the first line that does something. With a pattern you draw the shape once, and everything that you need has a name.</p>
<h3>Two jobs at once, worked through</h3>
<p>Take the line <code>if let Some(top) = stack.pop()</code> and look at it in slow motion. <code>stack.pop()</code> gives back a box, <code>Some(3)</code>. Against it the shape <code>Some(top)</code> is held. Does it start with <code>Some</code>, yes. Then what is inside gets the name <code>top</code>, and that is 3. Now the block runs, and in it <code>top</code> is a normal number. When the pile is empty, <code>None</code> comes, the shape does not fit, and nothing is named.</p>
<p>If you had to do this in two steps, you would first ask <code>is_some()</code> and then call <code>unwrap()</code>. Between the two there is room for an error: somebody changes one line and forgets the other. With a pattern there is no in between.</p>
''', kw=['pattern', 'while let', 'if let', 'for pattern', 'let pattern', 'parameter pattern'])

K.lesson('refutable', 'Refutable and irrefutable patterns', f'''
<h3>A hole that something might not fit</h3>
<p>There are two kinds of agreements. &ldquo;Take what is in the box&rdquo; always works. &ldquo;Take the apple out of the box&rdquo; works only if there is an apple in it.</p>
<p>A pattern to which everything fits is called irrefutable, one that can also fail is called refutable. The words are clumsy, the idea is simple. <code>x</code> or <code>(a, b)</code> for a pair always fits. <code>Some(x)</code> does not, since the box can be empty.</p>
{run('refutable')}
{compiler('error E0005: refutable pattern in local binding. The note says the pattern None is not covered, and the help suggests <code>let Some(x) = some_option_value else {{ todo!() }};</code>.')}
<h3>Why let is so strict</h3>
<p>A <code>let</code> line is a promise: after it the name exists. If the value was <code>None</code>, there would be nothing that <code>x</code> could be called. The program would not know how to continue. So the compiler demands that you say what should happen in the other case.</p>
<p>It suggests <code>let ... else</code>. This is one of the most useful forms in the whole language: take the thing out, and if there is none, leave here. <code>let Some(user) = find(id) else {{ return Err(NotFound) }};</code>. After that line <code>user</code> is simply there, without an additional level of indentation.</p>
<h3>Which place needs which kind</h3>
<p><code>let</code> without <code>else</code>, <code>for</code> and the inputs of a function need patterns that always fit. <code>if let</code>, <code>while let</code> and <code>let ... else</code> are made for those that may fail. In <code>match</code> both occur: all arms except the last one may fail, and together they have to cover everything.</p>
<p>If you use it the other way round, for example <code>if let x = 5</code>, the compiler warns you. A question whose answer is always yes is no question.</p>
''', kw=['refutable', 'irrefutable', 'E0005', 'let else'])

K.lesson('destruct', 'Destructuring structs, enums and tuples', f'''
<h3>Unpacking the lunch box</h3>
<p>You can take a lunch box apart layer by layer: open the lid, take out the small box, open this one too, there are the grapes. Or you say in one sentence: from the lunch box, in it the small box, from it the grapes.</p>
{viz('rspat')}
<h3>The map of the points</h3>
<p>In the animation you see a field with points from minus 5 to 5 in both directions. That is 11 times 11, so 121 points. Every colour shows which arm catches a point.</p>
<p>Step through the point (3, 3). It is not the origin, not on one of the axes. The fourth arm has the condition that x and y are equal. That is right, and so it is caught here, &ldquo;on the diagonal&rdquo;.</p>
<p>It would have fitted the fifth arm too, since 3 lies between 1 and 5. But the fourth is higher up. Swap the two lines in the text field and look at how the colours change. The order is part of the meaning.</p>
<p>Then move the point to (0, 4) and to (2, minus 1), and see which names are bound.</p>
{run('destruct')}
<h3>Reading the program</h3>
<p><code>let Point {{ x: a, y: b }} = p</code> takes the struct apart and gives the parts new names. In front of the colon is the name of the box, and after it the name that you want to have. If both are to be called the same, <code>Point {{ x, y }}</code> is enough.</p>
<p>In the <code>match</code> the second arm stands for &ldquo;x has to be 0, and I want to have y&rdquo;. So one half is a condition and the other one is a name. In a pattern a number is always a condition, and a name in small letters is always a new name.</p>
<p>Then come the messages. <code>Message::ChangeColor(Color::Hsv(h, s, v))</code> looks two levels deep, at the kind of message and at the kind of colour, and takes out three numbers. Without patterns that would be two questions nested in each other.</p>
<p>And the last line takes a pair and a point apart at once: 3 feet, 10 inches, at (3, minus 10).</p>
<h3>A trap with names</h3>
<p>Suppose you have <code>let wanted = 7;</code> and write <code>match n {{ wanted =&gt; ... }}</code>. That does not mean &ldquo;if n is equal to 7&rdquo;. It means "call it <code>wanted</code>, whatever it may be", and it catches everything. The compiler warns that the following arms can never be reached.</p>
<p>If you want to compare with a variable, take a condition: <code>x if x == wanted</code>. With a fixed value, <code>const WANTED: i32 = 7</code>, it works directly, and here you see what capital letters are good for.</p>
''', kw=['destructuring', 'struct pattern', 'enum pattern', 'nested pattern', 'tuple pattern'])

K.lesson('ignore', 'Ignoring parts: _, _name and ..', f'''
<h3>Leaving the envelope closed</h3>
<p>You are looking for the electricity bill in a pile of letters. With the others you do not have to open the envelope. A glance at the sender is enough.</p>
{run('ignore')}
<h3>Going through the output</h3>
<p>From five numbers the first, the third and the fifth are taken, and two underscores stand for the others. With the two dots it gets even shorter: the first and the last, whatever is in between.</p>
<p>Then a rule from life: if a setting has already been made, a new one must not overwrite it. <code>(Some(_), Some(_))</code> asks whether both are there. What is in them does not matter here.</p>
<p>The last part is the most interesting one. <code>if let Some(_) = s</code> looks at whether there is something in the box, without taking it out. That is why <code>s</code> can still be printed afterwards. If you had written <code>Some(_s)</code>, with a letter behind the underscore, the text would have moved into <code>_s</code>, and the box would be gone.</p>
{versus('Three ways to ignore', ['Pattern', 'Binds?', 'Moves the value?', 'Use for'], [
    ['_', 'No', 'No', 'A part you do not need'],
    ['_name', 'Yes', 'Yes, if not Copy', 'A value you keep but do not use yet'],
    ['..', 'No', 'No', 'All the remaining fields or items'],
], 'if let Some(_) = s keeps s usable, but if let Some(_s) = s would move the String into _s.')}
<h3>The dangerous underscore</h3>
<p>There is one place at which the underscore can cost you hours. Some functions give back something that has to be held on to, such as the key to a lock. <code>let _ = lock();</code> throws it away at once, so the lock is open again in the next line. <code>let _guard = lock();</code> holds on to it until the end of the block. One letter decides. In the chapter on threads you will come across it again.</p>
<h3>When you should not ignore</h3>
<p>In a <code>match</code> on your own enum the underscore as the last arm is convenient. If somebody adds a new kind next year, it will silently be treated like &ldquo;all the others&rdquo;. If you write out all the kinds, the compiler will lead you to each place that has to be thought about. With 4 or 5 kinds, write them out. With numbers, of which there are billions, you need the underscore.</p>
<h3>Two dots also protect the future</h3>
<p>In the case of structs, the two dots have yet another use. If you write <code>Order {{ id, total, .. }}</code>, then your code stays right when somebody adds a third box to the order next month. If you list all of them without the dots, the compiler reports each place at which the new box is missing.</p>
<p>Neither is better. If you only want to print something, take the dots. If you turn an order into a line for the tax office, leave them out on purpose. Then nobody can add a field <code>discount</code> without this place being looked at.</p>
''', kw=['_', 'underscore', '_name', '..', 'ignore pattern', 'rest pattern'])

K.lesson('guards', 'Match guards and @ bindings', f'''
<h3>The question at the door</h3>
<p>In the cinema the ticket is checked by its colour. Blue goes to hall 2. With one film a question is added: &ldquo;Are you sixteen?&rdquo; You cannot see that from the ticket. So there is one thing that can be seen from the shape, and one that has to be asked.</p>
<p>The question is called a guard, and it is an <code>if</code> behind the pattern.</p>
{run('guards')}
<h3>Three things in the output</h3>
<p>The number 4 fits <code>Some(x)</code>, and the question whether it is even is answered with yes. If the answer were no, the next arm would be tried. A guard that says no is therefore not the end. It goes on below.</p>
<p>In the second <code>match</code> it says <code>4 | 5 | 6 if y</code>. The 4 fits, but y is false, so &ldquo;no&rdquo;. The question applies to all three numbers.</p>
{note('In <code>4 | 5 | 6 if y</code> the guard is checked for every alternative, so it reads as (4 or 5 or 6) and y, never as 4 or 5 or (6 and y).', 'exam')}
<h3>Checking and keeping at the same time</h3>
<p>With <code>id: 3..=7</code> you find out that the number is in the range, but not which one it is. With <code>id: id_variable @ 3..=7</code> you get both. Read the <code>@</code> as &ldquo;and call it that&rdquo;. 5 is in the range, and it is printed. 11 is in the second one, but no name was given, and so the text can only say &ldquo;another range&rdquo;. 20 falls through to the last one.</p>
<h3>What the compiler can no longer do for you</h3>
<p>It checks whether you have thought of all the cases. It cannot look into guards for this. <code>x if x &gt; 0</code> and <code>x if x &lt;= 0</code> together cover everything, as every human sees. The compiler does not calculate that, and it demands another arm. So make the last one without a condition: <code>x =&gt; ...</code>. It is shorter as well.</p>
<h3>Ranges, and where they meet</h3>
<p>With numbers and letters you may write whole ranges: <code>0..=9</code>, <code>'a'..='z'</code>, or open to one side with <code>100..</code>. For marks this reads almost like the notice on the board: <code>90..=100</code> is an A, <code>75..=89</code> a B, and so on.</p>
<p>The compiler calculates along with this. If you leave a gap, for instance because you wrote <code>75..=88</code>, it says that 89 is not covered. If two ranges overlap, it points that out as well. You will hardly find that anywhere else, and it is worth more than it looks. A gap of one single mark could remain undiscovered for years, until somebody gets exactly 89.</p>
<p>Decimal numbers can be written in ranges too, but here there is no such complete check, since between 88.9 and 89 there are many more values.</p>
''', kw=['match guard', 'if guard', '@ binding', 'id_variable', 'or pattern with guard'])

K.lesson('slices', 'Slice patterns and binding modes', f'''
<h3>The queue at the counter</h3>
<p>At a counter you can see at a glance: nobody there, one person, two, or a whole queue with a first and a last one. You do not have to count.</p>
{run('slices')}
<h3>Patterns for lists</h3>
<p><code>[]</code> fits the empty list. <code>[one]</code> fits exactly one. <code>[first, second]</code> exactly two. <code>[first, .., last]</code> fits everything with at least two, no matter how long. Since the pair has already been caught above, only the longer ones arrive here. &ldquo;5 items from 3 to 5&rdquo;.</p>
<p><code>[head, tail @ ..]</code> takes off the first one and calls the rest <code>tail</code>. Nothing is copied here. <code>tail</code> is only a view of the same list beginning one further along, 16 bytes.</p>
<p>This is worth its weight for commands that somebody types in. You split the line into words and then write <code>match words {{ ["add", name] =&gt; ..., ["remove", name] =&gt; ..., ["quit"] =&gt; ..., _ =&gt; help() }}</code>. That is a complete small command language in five lines, and you will never again reach past the end of a list, since each arm guarantees how many words there are.</p>
<h3>Borrowing parts</h3>
<p>The lower part shows <code>ref</code> and <code>ref mut</code>. They mean: do not take this part out, only lend it to me. You will see them in older programs. Today you usually write a <code>&amp;</code> in front of the value instead: <code>match &amp;pair {{ (name, count) =&gt; ... }}</code>. Then the parts are borrowed by themselves.</p>
<p>This is why in most examples there is no <code>&amp;</code> in the arms, although you only have a reference in your hand. The compiler passes the borrowing on to the inside. It took some years until the language got this, and it has made the code a good deal quieter.</p>
<h3>A second example: the parcel shelf in the bakery</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Tevfik has a small bakery in Sinop on the Black Sea, and parcels are handed in there too. In the evening the driver comes with a scanner and reads one line per parcel. The lines look different: <code>IN 4471 Yilmaz</code>, <code>OUT 4471</code>, <code>BACK 4471 damaged</code>, and sometimes there is something unreadable.</p>
<p>The first program of a niece who is studying went through it with questions. How many words are there. If three, is the first one IN or BACK. If BACK, what does it say at the end. There were 34 lines with five levels, and at one point it reached for the third word in a line that had only two. On this evening the scanner sat there with a black display and the driver stood in the shop with 60 parcels.</p>
<p>The second version splits the line and writes down what the lines look like. <code>["IN", number, name]</code> goes onto the shelf. <code>["OUT", number]</code> goes away. <code>["BACK", number, "damaged"]</code> goes into the box for complaints. <code>["BACK", number, ..]</code> goes back normally, whatever may be written behind it. <code>[]</code> is an empty line, skip it. And everything else is written into a list with &ldquo;please look at it&rdquo;.</p>
<p>Six lines, each looks like the thing that it means. The order plays a part: if the line with the two dots stood above the one with &ldquo;damaged&rdquo;, then nothing would ever get into the box for complaints.</p>
<p>A few weeks later parcels with ice packs are introduced. There a temperature stands at the end, <code>IN 4502 Demir -12</code>. In the evening the list &ldquo;please look at it&rdquo; has four entries, all of the same kind. Nothing has crashed, and nothing has been lost. The niece adds a seventh line with a guard, <code>if temp &gt; -5</code>, and a warning for it. That evening she needs ten minutes.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A pattern describes the shape of a value and can pull out its parts. match, if let, while let, for, let and parameters all use patterns.</p>',
    '<p>let needs irrefutable patterns. Destructure structs, enums and tuples, at any depth. Ignore with _, _name and ...</p>',
    '<p>Guards add conditions. @ binds while testing. Slice patterns match by length. Matching on a reference binds by reference.</p>',
    '<p>The compiler checks exhaustiveness and unreachable arms across nested patterns, slices and ranges. Default binding modes (match ergonomics) were added in edition 2018, and edition 2024 tightened the rules for mixing them with explicit ref and &amp;.</p>')}
<h3>A wrong belief: a big match is slow because it asks from top to bottom</h3>
<p>It reads like that, and it also behaves like that. But the compiler does not build a ladder of questions out of it. With an enum it looks at the number of the kind and jumps directly to the right place, as if it were reaching into a drawer. With 3 kinds or with 60 it is the same step.</p>
<p>So write the arms in the order in which one can understand them best. And if it matters because two of them overlap, the narrower one goes first.</p>
''', kw=['slice pattern', '[first, .., last]', 'tail @ ..', 'ref', 'ref mut', 'binding mode', 'match ergonomics'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: take five receipts or messages from the last few days and write down their shapes. Not the content, only the build: shop, date, some lines, a total. Which part is always the same, which is a condition, and which one do you want to have a name for. Once you see shapes in things, the patterns write themselves.</p>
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
