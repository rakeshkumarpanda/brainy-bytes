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
{talk('Every reference in Rust has a lifetime: the stretch of code where it is valid. Most of the time the compiler works these out on its own, just like it works out types. Its job is simple to say: a reference must never outlive the value it points to. Here r tries to keep pointing at x after x has been dropped at the end of the block. The compiler draws the two lifetimes and sees that the borrow outlives the owner.')}
{run('dangle')}
{compiler('error E0597: x does not live long enough. Read the three labels: x is borrowed here, x dropped here while still borrowed, and the borrow later used here. This is the borrow checker comparing lifetimes.')}
{scene('The library card', '<p>A library book can be borrowed only while the library holds it. If the library sells the book, every borrow slip for it must already be returned. Lifetimes are the dates on those slips, and the compiler checks that no slip is dated after the sale.</p>')}
''', kw=['lifetime', 'borrow checker', 'E0597', 'dangling reference', 'scope'])

K.lesson('annot', 'Lifetime annotations in functions', f'''
{talk('Sometimes the compiler cannot work the lifetime out alone. longest takes two string slices and returns one of them, but which one depends on the values at run time. So the compiler asks you to say how the output relates to the inputs. You name a lifetime with an apostrophe and a short name, usually a. Writing a on both inputs and the output says: the result is valid only as long as both inputs are valid. Annotations never change how long anything lives. They only describe the relationships so the compiler can check them.')}
{run('noanno')}
{compiler('error E0106: missing lifetime specifier. The help explains why: this function’s return type contains a borrowed value, but the signature does not say whether it is borrowed from x or y. It suggests adding a named lifetime parameter.')}
{run('longest')}
{viz('rslife')}
{run('tooshort')}
{run('only_x')}
{note('Only tie the output to the inputs it really borrows from. first borrows only from x, so y gets no <code>\'a</code>, and the result may outlive y.', 'tip')}
''', kw=["'a", 'lifetime annotation', 'longest', 'E0106', 'generic lifetime parameter'])

K.lesson('structs', 'Lifetimes in structs and methods', f'''
{talk('A struct can hold references too, but then it needs a lifetime parameter, so the compiler can make sure the struct never outlives the data it points to. ImportantExcerpt holds a slice of a novel. While the excerpt exists, the novel text must stay alive. Methods on such a struct name the lifetime after impl, the same way generic types do.')}
{run('excerpt')}
{wwh('<code>struct ImportantExcerpt&lt;\'a&gt; {{ part: &amp;\'a str }}</code> means an ImportantExcerpt cannot outlive the str that part points to.',
     'A struct of references is a cheap view into data owned elsewhere, with no copying.',
     'The compiler checks every place the struct is used against the owner’s lifetime. Owning the data (String) avoids lifetimes, at the cost of a copy.')}
''', kw=['struct lifetime', 'ImportantExcerpt', "impl<'a>", 'method lifetime'])

K.lesson('elision', 'Lifetime elision: when you can leave them out', f'''
{talk('Early versions of Rust made people write lifetimes everywhere. The team noticed the same patterns again and again, so the compiler now fills them in using three rules, called the lifetime elision rules. If the rules give an answer, you write nothing. If not, the compiler asks you, like with longest.')}
{steps('The three elision rules', [
    '<b>Rule 1</b>: each reference parameter gets its own lifetime. <code>fn f(x: &amp;str, y: &amp;str)</code> becomes <code>fn f&lt;\'a, \'b&gt;(x: &amp;\'a str, y: &amp;\'b str)</code>.',
    '<b>Rule 2</b>: if there is exactly one input lifetime, it is given to every output reference. That covers first_word.',
    '<b>Rule 3</b>: if one of the inputs is <code>&amp;self</code> or <code>&amp;mut self</code>, the lifetime of self is given to every output reference. That covers most methods.',
])}
{run('elision')}
{table(['Signature', 'Rules used', 'Needs annotation?'], [
    ['<code>fn first_word(s: &amp;str) -&gt; &amp;str</code>', '1 and 2', 'No'],
    ['<code>fn head(&amp;self, x: &amp;str) -&gt; &amp;str</code>', '1 and 3', 'No'],
    ['<code>fn longest(x: &amp;str, y: &amp;str) -&gt; &amp;str</code>', '1 only, two inputs, no self', 'Yes'],
    ['<code>fn make() -&gt; &amp;str</code>', 'None, no input at all', 'Yes, usually <code>\'static</code> or return a String'],
])}
''', kw=['lifetime elision', 'elision rules', '&self', 'anonymous lifetime'])

K.lesson('static', "The 'static lifetime", f'''
{talk('The special lifetime static means the reference can live for the whole run of the program. Every string literal has it, because the text is stored inside the program file itself. When the compiler suggests adding static to fix an error, think twice. Usually the real fix is to return an owned String or to change who owns the data, not to make something live forever.')}
{run('static')}
{note('A bound <code>T: \'static</code> is different from a reference <code>&amp;\'static T</code>. It means T holds no short lived borrows, so an owned String satisfies it. thread::spawn needs this, because the new thread may outlive the caller.', 'exam')}
{run('together')}
{ladder(
    '<p>A lifetime is how long a reference is valid. A reference can never outlive what it points to.</p>',
    '<p>Annotations like <code>\'a</code> connect output lifetimes to inputs. Structs that hold references need a lifetime parameter. Elision fills in the common cases.</p>',
    '<p><code>\'static</code> lives for the whole program. T: \'static means no borrowed data inside. Annotations describe, they never extend.</p>',
    '<p>Lifetimes are a kind of generic parameter, with subtyping: a longer lifetime can be used where a shorter one is wanted. Variance decides how this flows through types like &amp;mut T. Higher ranked bounds, <code>for&lt;\'a&gt; Fn(&amp;\'a str)</code>, appear with closures over references.</p>')}
''', kw=["'static", 'string literal', "T: 'static", 'Box::leak'])

K.lesson('recap', 'Chapter summary', f'''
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
