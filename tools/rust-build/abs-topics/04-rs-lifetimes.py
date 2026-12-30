# Building abstractions 2.4: lifetimes. Follows The Rust Programming Language chapter 10.3 (dangling references and
# E0597, the borrow checker, longest with E0106 and with 'a, lifetime annotation syntax, lifetimes in struct
# definitions with ImportantExcerpt, the three lifetime elision rules, lifetimes on methods, the 'static lifetime,
# generics, bounds and lifetimes together), the Rust Reference on lifetime elision and the anonymous lifetime '_.
# Every output is from rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem

chapter('rs-lifetimes')
K = RKit()

K.code('dangle', r'''
fn main() {
    let r;
    {
        let x = 5;
        r = &x;
    }
    println!("r: {r}");
}
''', fail=True)

K.code('noanno', r'''
fn longest(x: &str, y: &str) -> &str {
    if x.len() > y.len() { x } else { y }
}

fn main() {
    println!("{}", longest("abcd", "xyz"));
}
''', fail=True)

K.code('longest', r'''
fn longest<'a>(x: &'a str, y: &'a str) -> &'a str {
    if x.len() > y.len() { x } else { y }
}

fn main() {
    let string1 = String::from("long string is long");
    {
        let string2 = String::from("xyz");
        let result = longest(string1.as_str(), string2.as_str());
        println!("The longest string is {result}");
    }
}
''')

K.code('tooshort', r'''
fn longest<'a>(x: &'a str, y: &'a str) -> &'a str {
    if x.len() > y.len() { x } else { y }
}

fn main() {
    let string1 = String::from("long string is long");
    let result;
    {
        let string2 = String::from("xyz");
        result = longest(string1.as_str(), string2.as_str());
    }
    println!("The longest string is {result}");
}
''', fail=True)

K.code('only_x', r'''
fn first<'a>(x: &'a str, _y: &str) -> &'a str {   // the result only borrows from x
    x
}

fn main() {
    let a = String::from("kept");
    let out;
    {
        let b = String::from("short lived");
        out = first(&a, &b);
    }
    println!("{out}");                             // fine: out depends only on a
}
''')

K.code('excerpt', r'''
struct ImportantExcerpt<'a> {
    part: &'a str,
}

impl<'a> ImportantExcerpt<'a> {
    fn level(&self) -> i32 {
        3
    }
    fn announce_and_return_part(&self, announcement: &str) -> &str {
        println!("Attention please: {announcement}");
        self.part
    }
}

fn main() {
    let novel = String::from("Call me Ishmael. Some years ago...");
    let first_sentence = novel.split('.').next().unwrap();
    let i = ImportantExcerpt { part: first_sentence };
    println!("excerpt: {}, level {}", i.part, i.level());
    println!("{}", i.announce_and_return_part("story time"));
}
''')

K.code('elision', r'''
fn first_word(s: &str) -> &str {                  // rule 1 + rule 2: output borrows from s
    s.split(' ').next().unwrap_or("")
}

struct Parser {
    text: String,
}

impl Parser {
    fn head(&self, _limit: &str) -> &str {         // rule 3: output borrows from self
        &self.text[..4]
    }
}

fn main() {
    println!("{}", first_word("hello world"));
    let p = Parser { text: String::from("rustacean") };
    println!("{}", p.head("ignored"));
}
''')

K.code('static', r'''
const GREETING: &'static str = "Namaste";       // stored in the program file itself

fn pick(n: u8) -> &'static str {
    match n {
        0 => "zero",
        1 => "one",
        _ => "many",
    }
}

fn main() {
    let leaked: &'static str = Box::leak(String::from("made at run time").into_boxed_str());
    println!("{GREETING} {} {} {}", pick(0), pick(5), leaked);
}
''')

K.code('together', r'''
use std::fmt::Display;

fn longest_with_an_announcement<'a, T>(x: &'a str, y: &'a str, ann: T) -> &'a str
where
    T: Display,
{
    println!("Announcement! {ann}");
    if x.len() > y.len() { x } else { y }
}

fn main() {
    let r = longest_with_an_announcement("apple", "banana", 42);
    println!("{r}");
}
''')

K.lesson('why', 'Why lifetimes exist', f'''
<h3>The address on the envelope</h3>
<p>A friend lives in a shared flat for a while and gives you the address. You write it in your notebook. In spring the friend moves out. The address in the notebook looks exactly the same as before. It is neat and complete, and a letter to it will arrive somewhere. Only not with your friend.</p>
<p>An address does not know by itself when it stops being right. Somebody has to write next to it: &ldquo;until March&rdquo;.</p>
<p>A reference in Rust is such an address. And the note &ldquo;until March&rdquo; is called a lifetime. It is not something that you give to a thing. It is there anyway, since every value is created at some time and goes at some time. The compiler only keeps a record of it.</p>
{run('dangle')}
{compiler('error E0597: x does not live long enough. Read the three labels: x is borrowed here, x dropped here while still borrowed, and the borrow later used here. This is the borrow checker comparing lifetimes.')}
<h3>Three labels, one story</h3>
<p>In the program there is an inner area. In it lives <code>x</code>, and <code>r</code> gets its address. Then the area ends, and <code>x</code> is given back. In the last line somebody wants to look at what <code>r</code> points to.</p>
<p>The compiler tells it in the right order. &ldquo;borrowed value does not live long enough&rdquo;, here you wrote down the address. "<code>x</code> dropped here while still borrowed&ldquo;, here the friend moved out. &rdquo;borrow later used here", here you wanted to send the letter. If any one of the three things were missing, there would be no problem. If you had not used <code>r</code> after the area, the program would be allowed.</p>
<p>This is worth remembering. A lifetime error always consists of three places: borrowed, gone, still used. Look for these three in the message, and you will know which one you can change.</p>
{scene('The library card', '<p>A library book can be borrowed only while the library holds it. If the library sells the book, every borrow slip for it must already be returned. Lifetimes are the dates on those slips, and the compiler checks that no slip is dated after the sale.</p>')}
<h3>You have been working with it for a long time</h3>
<p>Everything you have borrowed since chapter 1.2 had a lifetime. You just did not have to write it down, because the compiler could work it out on its own. This chapter is about the few places in which it cannot. There it needs a sentence from you.</p>
<p>Many people are afraid of the strange notation with the apostrophe. But it says very little, and there are only three places where you need it: functions with several references, structs that contain references, and rarely in a condition.</p>
''', kw=['lifetime', 'borrow checker', 'E0597', 'dangling reference', 'scope'])

K.lesson('annot', 'Lifetime annotations in functions', f'''
<h3>The parcel from two neighbours</h3>
<p>You ask two neighbours to each lend you a ladder. You take the longer one. The first neighbour needs theirs back on Friday, the second one on Wednesday. Until when may you plan with the ladder. As long as you do not know which one you will take, you have to count on Wednesday. The earlier of the two dates is the only one you can rely on.</p>
<p>This is precisely the situation of the function <code>longest</code>. It gets two texts and gives back one. Which one is only decided when the program is running. But the compiler has to know today how long the result is valid.</p>
{run('noanno')}
{compiler('error E0106: missing lifetime specifier. The help explains why: this function’s return type contains a borrowed value, but the signature does not say whether it is borrowed from x or y. It suggests adding a named lifetime parameter.')}
<h3>Why the compiler asks</h3>
<p>It could look into the function and see that both are possible. It does not do this on purpose. What counts is the sign at the hatch. If the inside of a function could change what is allowed on the outside, then a small change in one place would suddenly cause errors in twenty others.</p>
<p>So it asks: the result is borrowed, but from whom. From x or from y. Please write it on the sign.</p>
{run('longest')}
<h3>Reading the sign</h3>
<p><code>fn longest&lt;'a&gt;(x: &amp;'a str, y: &amp;'a str) -&gt; &amp;'a str</code>. Read <code>'a</code> as &ldquo;tick a&rdquo;, it is only a name. The sentence means: there is a span of time, call it a. Both texts are valid at least that long. And the result is valid for that long too.</p>
<p>This changes nothing about how long anything lives. You do not extend anything with it. You only describe how the times belong together, just as a note &ldquo;return both ladders by Wednesday&rdquo; does not change the calendar.</p>
{viz('rslife')}
<h3>Watching the bars</h3>
<p>In the animation there is a bar for each text. <code>string2</code> is created in the inner area and ends there. The overlap of the two is <code>'a</code>. As long as the result is used inside this bar, it is allowed.</p>
<p>Now tick the box &ldquo;Print the result after the inner block ends&rdquo;. The use moves out of the overlap, and the error comes. And now the interesting experiment: leave it ticked and make <code>string1</code> much longer. The result would certainly be <code>string1</code>, and that is still alive. The error stays. The compiler does not look at what is written in the texts. It only looks at the sign.</p>
{run('tooshort')}
{run('only_x')}
<h3>Only name what matters</h3>
<p>In the last program the function gives back <code>x</code> every time. <code>y</code> has nothing to do with the result, and so it does not get an <code>'a</code>. The result only depends on the first text, and it may be used after the second one has gone. The output is &ldquo;kept&rdquo;.</p>
<p>If you write the <code>'a</code> on both here out of habit, the program is refused, although nothing is wrong with it. So a sign with too much on it is as bad as one with too little. Ask yourself with each input: could a piece of it be in the result. If not, leave it out.</p>
{note('Only tie the output to the inputs it really borrows from. first borrows only from x, so y gets no <code>\'a</code>, and the result may outlive y.', 'tip')}
<h3>What to do when the message comes</h3>
<p>Let us take the refused program with <code>string2</code> and repair it in all the ways that exist, since they are the same every time.</p>
<p>First way: use it earlier. Print the result inside the block, while both texts are still there. It costs nothing and is often enough.</p>
<p>Second way: create it earlier. If <code>string2</code> is made before the block and not inside it, it lives as long as <code>string1</code>. One line moves up by three lines.</p>
<p>Third way: give away something of your own. The function gives back a <code>String</code> instead of <code>&amp;str</code>, so it copies the longer one. After that there is no <code>'a</code> in the signature any more, and the caller can do what they like with it. For texts of a few words the cost cannot be measured.</p>
<p>If you try them in this order, you will be finished within a few minutes with almost every lifetime error.</p>
''', kw=["'a", 'lifetime annotation', 'longest', 'E0106', 'generic lifetime parameter'])

K.lesson('structs', 'Lifetimes in structs and methods', f'''
<h3>The bookmark with a name on it</h3>
<p>You make notes about a book. You could copy the sentence out, then your notes stand on their own. Or you write &ldquo;page 40, third sentence&rdquo;. This is shorter, but the note is worthless without the book. If somebody throws the book away, you can throw the notes away as well.</p>
<p>A struct with a text in it, <code>String</code>, is the copy. A struct with a reference in it, <code>&amp;str</code>, is the page number. With the second kind Rust insists that this is written on the outside.</p>
{wwh('<code>struct ImportantExcerpt&lt;\'a&gt; {{ part: &amp;\'a str }}</code> means an ImportantExcerpt cannot outlive the str that part points to.',
     'A struct of references is a cheap view into data owned elsewhere, with no copying.',
     'The compiler checks every place the struct is used against the owner’s lifetime. Owning the data (String) avoids lifetimes, at the cost of a copy.')}
{run('excerpt')}
<h3>What the output shows</h3>
<p><code>novel</code> is the book. <code>first_sentence</code> is a piece of it, up to the first full stop. <code>ImportantExcerpt</code> holds only the bookmarks to it, 16 bytes. The first line prints the piece, and then a method is called that prints an announcement and gives back the piece.</p>
<p>The <code>'a</code> behind the name of the struct is the note on the outside: Attention, I am borrowing something and can live no longer than it does. If you try to put the excerpt into a list that lives longer than the novel, the compiler will stop you.</p>
<h3>Copy or page number</h3>
<p>Beginners put references in structs because they have heard that copying is slow. Then the <code>'a</code> creeps into every function that touches the struct, and after an evening everything is full of it.</p>
<p>A good rule: begin with <code>String</code> in structs. A copied sentence costs perhaps 50 billionths of a second. References in structs are worth it if you take a large text apart and only need the pieces for a short time, for example when reading a file of 500 megabytes with a million lines. There a million copies would be about 50 thousandths of a second plus the memory for them, and you do not need any of that.</p>
<p>Many experienced people have programs with ten thousand lines in which a struct with a lifetime turns up twice.</p>
<h3>Two clocks in one struct</h3>
<p>Sometimes a struct holds two references that have nothing to do with each other, for example a text that is searched through and a list of words to be left out. If you write the same <code>'a</code> on both, you are saying that the results are only valid as long as both are there. If the list of words is only needed for a moment, this is too strict.</p>
<p>Then you give out two names, <code>'text</code> and <code>'words</code>. You are allowed to choose any name, and it does not have to be a single letter. A sign that says <code>Finder&lt;'text, 'words&gt;</code> explains itself. But only do this when the compiler refuses something that should really work. In most programs one name is enough for the whole life of the project.</p>
''', kw=['struct lifetime', 'ImportantExcerpt', "impl<'a>", 'method lifetime'])

K.lesson('elision', 'Lifetime elision: when you can leave them out', f'''
<h3>What goes without saying</h3>
<p>If somebody says &ldquo;pass me the salt&rdquo;, nobody asks: whose salt, from which table, until when. There is only one sensible meaning. In the first versions of Rust you had to write the <code>'a</code> everywhere, and it was always the same few patterns. So these patterns were built into the compiler. This is called elision, leaving out.</p>
{steps('The three elision rules', [
    '<b>Rule 1</b>: each reference parameter gets its own lifetime. <code>fn f(x: &amp;str, y: &amp;str)</code> becomes <code>fn f&lt;\'a, \'b&gt;(x: &amp;\'a str, y: &amp;\'b str)</code>.',
    '<b>Rule 2</b>: if there is exactly one input lifetime, it is given to every output reference. That covers first_word.',
    '<b>Rule 3</b>: if one of the inputs is <code>&amp;self</code> or <code>&amp;mut self</code>, the lifetime of self is given to every output reference. That covers most methods.',
])}
<h3>The three rules in plain words</h3>
<p>First: every reference that goes in gets its own time span. Second: if only one goes in, then what comes out belongs to it. From whom else. Third: if there is a <code>&amp;self</code>, then what comes out belongs to the object. If you ask a parser for the beginning of its text, then the answer comes from the parser and not from the number that you gave it with it.</p>
<p>If there is still something open after these three rules, the compiler asks you. It does not guess.</p>
{run('elision')}
{table(['Signature', 'Rules used', 'Needs annotation?'], [
    ['<code>fn first_word(s: &amp;str) -&gt; &amp;str</code>', '1 and 2', 'No'],
    ['<code>fn head(&amp;self, x: &amp;str) -&gt; &amp;str</code>', '1 and 3', 'No'],
    ['<code>fn longest(x: &amp;str, y: &amp;str) -&gt; &amp;str</code>', '1 only, two inputs, no self', 'Yes'],
    ['<code>fn make() -&gt; &amp;str</code>', 'None, no input at all', 'Yes, usually <code>\'static</code> or return a String'],
])}
<h3>Going through the table</h3>
<p><code>first_word</code> has one input, so rule two is enough. <code>head</code> has two, but one is <code>&amp;self</code>, so rule three. <code>longest</code> has two and no <code>self</code>. Neither fits, and you have to say it yourself.</p>
<p>The last row is a special one: nothing goes in, and yet a reference is supposed to come out. From whom would it be borrowed. Either it is a text that is fixed in the program, or it is a mistake, and you wanted to give back a <code>String</code>. In nine out of ten cases it is the second.</p>
<p>Sometimes rule three is wrong for you. If a method gives back something from its argument and not from <code>self</code>, then the rule assumes the wrong one, and an error appears in a place where you did not expect it. Then write the <code>'a</code> out, and it is settled.</p>
<h3>Why you should still know the rules</h3>
<p>One could say: if the compiler fills it in anyway, I do not need to care. It gets interesting when a borrow lasts longer than you thought. You call <code>let first = list.first_open();</code> and then want to append something to <code>list</code>. The compiler refuses, and at first you do not see why. After rule three <code>first</code> belongs to <code>list</code>, because the function has a <code>&amp;self</code>. As long as you still need <code>first</code>, <code>list</code> is lent out.</p>
<p>So nothing is written there, and still something applies. If you are puzzled why something is still borrowed, write the hidden <code>'a</code> out in your mind. Nine times out of ten you then see the connection.</p>
''', kw=['lifetime elision', 'elision rules', '&self', 'anonymous lifetime'])

K.lesson('static', 'The \'static lifetime', f'''
<h3>The inscription above the door</h3>
<p>Above some old doors there is a year chiselled in stone. It was there before you came and will still be there when you are gone. You never have to worry about whether it is still valid.</p>
<p>In Rust this span is called <code>'static</code>: as long as the program runs. Every text that stands in quotation marks in your code is like that, since it is in the program file itself.</p>
{run('static')}
<h3>Four texts that never go away</h3>
<p><code>GREETING</code> is in the file. <code>pick</code> gives back one of three fixed texts, and so the sign can say <code>&amp;'static str</code>, although nothing goes in. The last one is different. It is made while the program runs, and then <code>Box::leak</code> deliberately leaves it lying there for ever. This is a memory leak on purpose, and it is fine if it happens once at the start, for example for a setting. In a loop it would be a bad idea.</p>
<h3>The misunderstanding with the bound</h3>
<p>You will sometimes see <code>T: 'static</code> in a condition, above all with threads, and most people read it wrongly. It does not mean &ldquo;this thing lives for ever&rdquo;. It means &ldquo;this thing does not contain any borrowed address that could become invalid&rdquo;. A <code>String</code> fulfils it, a number as well. Both are independent. They can be thrown away tomorrow, and still nobody is waiting for them back.</p>
<p>If the compiler demands <code>'static</code> from you, this is nearly always a request to pass on something of its own and not something borrowed.</p>
{run('together')}
<h3>All three in one function</h3>
<p>Here the things from the last three chapters meet: a time span <code>'a</code>, an open type <code>T</code> and a condition on it. Read from left to right: for some span and some type that can be displayed, take two texts and an announcement. The announcement gets no <code>'a</code>, as it does not turn up in the result. &ldquo;Announcement! 42&rdquo; and then &ldquo;banana&rdquo;, since six letters are more than five.</p>
<p>If you can read this line, you can read practically every Rust signature that you will come across.</p>
{note('A bound <code>T: \'static</code> is different from a reference <code>&amp;\'static T</code>. It means T holds no short lived borrows, so an owned String satisfies it. thread::spawn needs this, because the new thread may outlive the caller.', 'exam')}
<h3>When the compiler suggests &rsquo;static</h3>
<p>Sometimes the help says that one could write <code>'static</code>. Be careful with this. It makes the message go away in this place and moves it to the next one, where somebody would then have to deliver a text that lives for ever. Ask yourself first: who owns the text, and why does that owner go so early. The solution is usually there. Either let the owner live longer, so create it further out, or give back something of its own.</p>
<h3>A second example: the reading glasses at the museum desk</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ragnheiður works at the cash desk of a small museum in Akureyri in the north of Iceland. Visitors can borrow reading glasses and a folder with the texts in large print. The glasses belong to the museum. The folder is on loan itself, it comes from the library and goes back there on Saturdays at noon.</p>
<p>One Saturday a visitor comes at eleven and wants to have the folder until the afternoon. Ragnheiður says no. She does not know whether the visitor will be finished before twelve. She does not have to know either. She knows only that the folder goes at twelve, and so she writes &ldquo;until 12&rdquo; on the slip. For the glasses she writes &ldquo;until closing time&rdquo;.</p>
<p>Then somebody asks for &ldquo;either the folder or the large plan, whichever is better readable&rdquo;. The plan belongs to the museum. Ragnheiður still writes &ldquo;until 12&rdquo; on it, because on the slip it does not say which of the two it will be. The visitor finds this pedantic. But if the slip said &ldquo;until closing time&rdquo; and it was the folder, then somebody from the library would be standing there in vain at twelve.</p>
<p>Afterwards she thinks about how to make it easier. If she made a copy of the folder that belongs to the museum, then she would never again have to write a time on it. This costs an hour at the photocopier, once. She does it on Monday.</p>
<p>Three things from this chapter are in it. The shorter date applies if it is not certain which one it will be. The slip counts and not what will probably happen. And a copy of your own puts an end to the whole discussion, at a price that you pay once.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A lifetime is how long a reference is valid. A reference can never outlive what it points to.</p>',
    '<p>Annotations like <code>\'a</code> connect output lifetimes to inputs. Structs that hold references need a lifetime parameter. Elision fills in the common cases.</p>',
    '<p><code>\'static</code> lives for the whole program. T: \'static means no borrowed data inside. Annotations describe, they never extend.</p>',
    '<p>Lifetimes are a kind of generic parameter, with subtyping: a longer lifetime can be used where a shorter one is wanted. Variance decides how this flows through types like &amp;mut T. Higher ranked bounds, <code>for&lt;\'a&gt; Fn(&amp;\'a str)</code>, appear with closures over references.</p>')}
<h3>A wrong belief: with &rsquo;a I can make something live longer</h3>
<p>Nearly everyone tries this. The compiler says &ldquo;does not live long enough&rdquo;, and you write <code>'a</code> somewhere in the hope that it will then live longer. That cannot work. A label on the milk does not change when it goes off. It only says so.</p>
<p>If something really has to live longer, there are three ways: create it further out, move it to where it is needed, or make a copy. Everything else only rewrites the note.</p>
''', kw=["'static", 'string literal', "T: 'static", 'Box::leak'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: look for three things that you have at the moment but that do not belong to you, a book, a login, a parking permit. Write down next to each one until when it is valid and who decides that. If you do not know with one of them, you have found a lifetime that nobody has written down.</p>
{recap([
    '<b>Lifetimes</b> are how long references stay valid. The borrow checker rejects borrows that outlive the owner (E0597).',
    '<b>Annotations</b> like <code>fn f&lt;\'a&gt;(x: &amp;\'a str) -&gt; &amp;\'a str</code> relate outputs to inputs. They never extend a life.',
    '<b>Structs</b> holding references need <code>&lt;\'a&gt;</code> and cannot outlive the data.',
    '<b>Elision</b>: one input or a &amp;self method needs no annotations.',
    '<b>\'static</b> lives the whole program. String literals have it.'],
    'Building abstractions 2.5: closures, functions that capture their surroundings.')}
{files('Three tasks: the longer of two words, a struct that views a slice, and a method returning part of self.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a lifetime describe?', ['How long a program runs', 'How long a reference stays valid', 'How long a loop runs', 'The age of a crate'], 1, 'References.', 'The compiler checks it.')
K.quiz('e', 'How is a lifetime parameter written?', ['&lt;a&gt;', "&lt;'a&gt;", '&lt;#a&gt;', '&lt;@a&gt;'], 1, 'An apostrophe.', "Then use it as &amp;'a str.")
K.quiz('e', 'Which error means a value was dropped while still borrowed?', ['E0308', 'E0597', 'E0004', 'E0382'], 1, 'Does not live long enough.', 'The borrow checker gives it.')
K.quiz('m', 'Why does longest need an annotation but first_word does not?', ['longest is longer', 'longest has two reference inputs, so elision cannot pick one', 'first_word is unsafe', 'Both need it'], 1, 'Elision rule 2.', 'One input means no question.')
K.quiz('m', 'Do lifetime annotations change how long values live?', ['Yes', 'No, they only describe relationships for the checker', 'Only for String', 'Only in release'], 1, 'Descriptive.', 'They never extend a life.')
K.quiz('m', "In <code>fn longest&lt;'a&gt;(x: &amp;'a str, y: &amp;'a str) -&gt; &amp;'a str</code>, how long is the result valid?", ['As long as x', 'As long as the shorter of x and y', 'Forever', 'As long as y'], 1, 'Overlap.', "'a is the part both share.")
K.quiz('m', 'Which elision rule covers methods with &amp;self?', ['Rule 1', 'Rule 2', 'Rule 3', 'None'], 2, 'Self wins.', 'The output gets self’s lifetime.')
K.quiz('h', "What is the lifetime of a string literal like \"hi\"?", ["'a", "'static", "'b", 'None'], 1, 'In the binary.', 'Lives the whole program.')
K.quiz('h', 'Why does a struct holding <code>&amp;str</code> need a lifetime parameter?', ['For speed', 'So the compiler can check the struct never outlives the text', 'Structs cannot hold references', 'For Debug'], 1, 'Safety.', 'Or store a String instead.')
K.quiz('h', "What does the bound <code>T: 'static</code> mean?", ['T is a literal', 'T holds no non static borrows, so it may live as long as needed', 'T lives forever', 'T is const'], 1, 'Owned data passes.', 'thread::spawn needs it.')
K.quiz('x', "Can a <code>&amp;'static str</code> be passed where a <code>&amp;'a str</code> is expected?", ['No', "Yes, a longer lifetime is a subtype of a shorter one", 'Only with clone', 'Only in unsafe'], 1, 'Subtyping.', 'Longer works where shorter is wanted.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'longest("long string is long", "xyz") returns a slice of how many bytes?', '19', 'The longer one.', ['"long string is long" has 19 characters.', 'All ASCII.', eq('19')], check=19)
K.calc('e', 'How many lifetime elision rules are there for functions?', '3', 'Count them.', ['Each input gets one, one input goes to outputs.', 'self goes to outputs.', eq('3 rules')], check=3)
K.calc('m', 'In the rslife picture (inner block version), string2 lives on lines 4 to 7. The result is printed on line 8. How many lines past the end of string2 is that?', '1', 'Subtract.', ['string2 ends at line 7.', 'Line 8 is one past.', eq('1 line, enough for E0597')], check=1)
K.calc('m', 'A function has inputs <code>&amp;self</code>, <code>&amp;str</code> and <code>&amp;str</code>. By rule 1, how many input lifetimes are there?', '3', 'One per reference.', ['self, x and y.', 'Each gets its own.', eq('3')], check=3)
K.calc('h', '"Call me Ishmael. Some years ago..." split at the first dot. How many bytes is the first part?', '15', 'Count up to the dot.', ['"Call me Ishmael" is 4 + 1 + 2 + 1 + 7.', 'The dot itself is not included.', eq('15 bytes')], check=15)
K.calc('h', 'p.head(...) returns <code>&amp;self.text[..4]</code> with text "rustacean". How many letters does it return?', '4', 'Range up to 4.', ['Bytes 0 to 3.', '"rust".', eq('4')], check=4)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('longer', 'e', 'The longer word',
         '<p>Write <code>longer&lt;\'a&gt;(a: &amp;\'a str, b: &amp;\'a str) -&gt; &amp;\'a str</code>. Return a if it is at least as long as b, otherwise b.</p>',
         '''
fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    todo!()
}
''', [('longer("apple", "fig")', '"apple"'), ('longer("ab", "cd")', '"ab"'), ('longer("", "x")', '"x"')],
         '''
fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}
''', 'Compare with len() and return one of the two.', '<p>Without <code>\'a</code> the compiler cannot tell which input the result borrows from.</p>')
K.assign('view', 'm', 'A struct that views text',
         '<p>Finish <code>Highlight&lt;\'a&gt;</code>: <code>new(text: &amp;\'a str) -&gt; Self</code> stores the first word of the text (up to the first space), and <code>word(&amp;self) -&gt; &amp;str</code> returns it.</p>',
         '''
struct Highlight<'a> {
    word: &'a str,
}

impl<'a> Highlight<'a> {
    fn new(text: &'a str) -> Self {
        todo!()
    }
    fn word(&self) -> &str {
        todo!()
    }
}

fn first(text: &str) -> String {
    Highlight::new(text).word().to_string()
}
''', [('first("hello big world")', '"hello"'), ('first("solo")', '"solo"')],
         '''
struct Highlight<'a> {
    word: &'a str,
}

impl<'a> Highlight<'a> {
    fn new(text: &'a str) -> Self {
        Highlight { word: text.split(' ').next().unwrap_or("") }
    }
    fn word(&self) -> &str {
        self.word
    }
}

fn first(text: &str) -> String {
    Highlight::new(text).word().to_string()
}
''', '<code>text.split(\' \').next().unwrap_or("")</code> gives the first word as a slice.', '<p>No text is copied. The struct only holds a pointer and a length into the caller’s string.</p>')
K.assign('tail', 'h', 'Return part of self',
         '<p>Add the method <code>tail(&amp;self, n: usize) -&gt; &amp;str</code> to Log, returning the last n bytes of its text, or the whole text if n is bigger. No lifetime annotation is needed, thanks to elision rule 3.</p>',
         '''
struct Log {
    text: String,
}

impl Log {
    fn tail(&self, n: usize) -> &str {
        todo!()
    }
}

fn check(t: &str, n: usize) -> String {
    Log { text: t.to_string() }.tail(n).to_string()
}
''', [('check("error at line 42", 2)', '"42"'), ('check("ok", 10)', '"ok"')],
         '''
struct Log {
    text: String,
}

impl Log {
    fn tail(&self, n: usize) -> &str {
        let start = self.text.len().saturating_sub(n);
        &self.text[start..]
    }
}

fn check(t: &str, n: usize) -> String {
    Log { text: t.to_string() }.tail(n).to_string()
}
''', '<code>saturating_sub</code> stops at 0 instead of going below.', '<p>The returned slice borrows from self, so a Log must stay alive while its tail is used.</p>')

K.must('Lifetimes', 'How long a reference is valid. A reference may never outlive its owner (E0597).')
K.must('Annotations', "fn f&lt;'a&gt;(x: &amp;'a str, y: &amp;'a str) -&gt; &amp;'a str ties the output to both inputs. They describe, never extend.")
K.must('Structs', "A struct holding references needs &lt;'a&gt; and cannot outlive the data it views.")
K.must('Elision', 'Each input gets a lifetime. One input or &amp;self passes it to outputs. Otherwise annotate.')
K.must("'static", "Lives for the whole program. String literals are &amp;'static str. T: 'static means no short borrows.")

T = K.topic(
    slug='rs-lifetimes', topic='rs-lifetimes', step=(2, 'Lifetimes and closures', 'rs-a2', 'How long references live, and functions that capture their surroundings.', 'Intermediate'),
    title='Lifetimes: how long references live', short='Lifetimes', badge='2.4', minutes=55,
    lead='Why the borrow checker compares lifetimes, how to annotate functions like longest, structs that hold references, the three elision rules, and what static really means.',
    desc="Rust lifetimes, borrow checker, E0597 does not live long enough, E0106 missing lifetime specifier, lifetime annotation 'a, longest, struct with lifetime, ImportantExcerpt, lifetime elision rules, &self, 'static, T: 'static, subtyping",
    summary='Lifetimes, annotations, structs with references, elision and static.',
    keywords=['lifetime', "'a", 'elision', "'static", 'borrow checker'],
    recap='<p>Every reference has a lifetime, and the checker makes sure none outlives its owner. Annotations describe how output borrows relate to inputs, and elision covers the common cases.</p>',
    added='2026-12-03')
