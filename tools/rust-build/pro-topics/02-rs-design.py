# Pro level 5.2: idiomatic design. Follows the Rust API Guidelines (naming, C-CONV conversions with From, TryFrom,
# AsRef, C-NEWTYPE, C-BUILDER, C-COMMON-TRAITS such as Debug, Clone, Default, PartialEq), the Rust Design Patterns
# book (newtype, builder, RAII guards, typestate through generics and PhantomData, "make invalid states
# unrepresentable"), the std docs for From, Into, TryFrom, FromStr and Drop, and the Canadian Aviation Safety Board
# report on Air Canada Flight 143 (the Gimli Glider, 23 July 1983), which ran out of fuel after a mix up between
# pounds and kilograms. Outputs below are real runs with rustc 1.100.1.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack

chapter('rs-design')
K = RKit()

K.code('newtype', r'''
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd)]
struct Kg(f64);

#[derive(Debug, Clone, Copy)]
struct Pounds(f64);

impl From<Pounds> for Kg {
    fn from(p: Pounds) -> Kg {
        Kg(p.0 * 0.453_592)
    }
}

fn enough_fuel(have: Kg, need: Kg) -> bool {
    have >= need
}

fn main() {
    let need = Kg(22_300.0);
    let gauge = Pounds(22_300.0);                     // the number looks right, the unit is not
    let have: Kg = gauge.into();                     // the conversion has to be written out
    println!("{gauge:?} is {:.0} kg", have.0);
    println!("enough fuel: {}", enough_fuel(have, need));
}
''')

K.code('newtypefail', r'''
struct Kg(f64);
struct Pounds(f64);

fn enough_fuel(have: Kg, need: Kg) -> bool {
    have.0 >= need.0
}

fn main() {
    let ok = enough_fuel(Pounds(22_300.0), Kg(22_300.0));
    println!("{ok}");
}
''', fail=True)

K.code('builder', r'''
#[derive(Debug)]
struct Request {
    url: String,
    method: String,
    timeout_secs: u64,
    retries: u8,
}

#[derive(Default)]
struct RequestBuilder {
    url: String,
    method: Option<String>,
    timeout_secs: Option<u64>,
    retries: Option<u8>,
}

impl RequestBuilder {
    fn new(url: &str) -> Self {
        RequestBuilder { url: url.to_string(), ..Default::default() }
    }
    fn method(mut self, m: &str) -> Self { self.method = Some(m.to_string()); self }
    fn timeout(mut self, s: u64) -> Self { self.timeout_secs = Some(s); self }
    fn retries(mut self, n: u8) -> Self { self.retries = Some(n); self }
    fn build(self) -> Result<Request, String> {
        if !self.url.starts_with("https://") {
            return Err(format!("{} is not https", self.url));
        }
        Ok(Request {
            url: self.url,
            method: self.method.unwrap_or_else(|| "GET".into()),
            timeout_secs: self.timeout_secs.unwrap_or(30),
            retries: self.retries.unwrap_or(0),
        })
    }
}

fn main() {
    let r = RequestBuilder::new("https://example.com/api").timeout(5).retries(3).build();
    println!("{r:?}");
    let plain = RequestBuilder::new("https://example.com").build().unwrap();
    println!("defaults: {} {} {}s {} retries", plain.method, plain.url, plain.timeout_secs, plain.retries);
    println!("{:?}", RequestBuilder::new("http://old.site").method("POST").build());
}
''')

K.code('typestate', r'''
use std::marker::PhantomData;

struct Unpaid;
struct Paid;
struct Shipped;

struct Order<State> {
    id: u32,
    _state: PhantomData<State>,     // zero bytes: the state lives only in the type
}

impl Order<Unpaid> {
    fn new(id: u32) -> Self { println!("order {id} created"); Order { id, _state: PhantomData } }
    fn pay(self) -> Order<Paid> { println!("order {} paid", self.id); Order { id: self.id, _state: PhantomData } }
}

impl Order<Paid> {
    fn ship(self) -> Order<Shipped> { println!("order {} shipped", self.id); Order { id: self.id, _state: PhantomData } }
}

impl Order<Shipped> {
    fn track(&self) -> String { format!("order {} is on its way", self.id) }
}

fn main() {
    let o = Order::new(42).pay().ship();
    println!("{}", o.track());
    println!("size of an Order: {} bytes", std::mem::size_of::<Order<Shipped>>());
}
''')

K.code('typestatefail', r'''
use std::marker::PhantomData;

struct Unpaid;
struct Paid;

struct Order<State> {
    id: u32,
    _state: PhantomData<State>,
}

impl Order<Unpaid> {
    fn new(id: u32) -> Self { Order { id, _state: PhantomData } }
}

impl Order<Paid> {
    fn ship(self) { println!("shipping {}", self.id) }
}

fn main() {
    Order::new(42).ship();
}
''', fail=True)

K.code('convert', r'''
use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Percent(u8);

impl TryFrom<i32> for Percent {
    type Error = String;
    fn try_from(v: i32) -> Result<Self, Self::Error> {
        if (0..=100).contains(&v) { Ok(Percent(v as u8)) } else { Err(format!("{v} is not between 0 and 100")) }
    }
}

impl FromStr for Percent {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, Self::Err> {
        let n: i32 = s.trim_end_matches('%').parse().map_err(|_| format!("{s} is not a number"))?;
        Percent::try_from(n)
    }
}

fn main() {
    println!("{:?}", Percent::try_from(75));
    println!("{:?}", Percent::try_from(140));
    let p: Result<Percent, _> = "30%".parse();       // parse uses FromStr
    println!("{p:?}");
    println!("{:?}", "lots".parse::<Percent>());
    let big: i64 = 7i32.into();                      // From is free when it cannot fail
    println!("{big}");
}
''')

K.code('raii', r'''
struct Guard(&'static str);

impl Drop for Guard {
    fn drop(&mut self) {
        println!("  cleaning up {}", self.0);
    }
}

fn work(fail: bool) -> Result<(), String> {
    let _db = Guard("database connection");
    let _lock = Guard("file lock");
    if fail {
        return Err("something went wrong".into());   // both guards still clean up
    }
    println!("  work done");
    Ok(())
}

fn main() {
    println!("first call:");
    println!("{:?}", work(false));
    println!("second call:");
    println!("{:?}", work(true));
}
''')

K.lesson('why', 'Design with types', f'''
<h3>Two keys that look the same</h3>
<p>In many houses the key for the cellar looks like the key for the letter box. You stand there with a crate in your arm and try the wrong one. If the locksmith had made one round and one square, this would never happen. Nobody would have to be careful.</p>
<p>This is what this chapter is about. Rust checks types. If two different things have the same type, it cannot help you. If you give them different types, it catches the mix-up before the program ever runs. Good design in Rust means above all building the keys so that the wrong one does not fit.</p>
{scene('The Gimli Glider', '<p>On 23 July 1983 an Air Canada Boeing 767 ran out of fuel halfway between Montreal and Edmonton. Canada was switching to metric, and the ground crew worked out the fuel using pounds where kilograms were needed, so the plane carried less than half the fuel it should have. The pilots glided it to a landing at an old air base in Gimli, and everyone survived. To a program both values are just numbers. A Kg type and a Pounds type make that mix up a compile error.</p>')}
<h3>What happened in the aeroplane</h3>
<p>The number 22,300 was correct. It was just pounds, and everybody took it for kilograms. A pound is a little less than half a kilogram, so less than half of the fuel needed was on board. The crew and the ground staff had calculated and even checked it, with the wrong factor both times. The number on its own does not say what it means.</p>
<p>In a program it is <code>fn enough(fuel: f64)</code>. You can put anything into it: pounds, kilograms, litres, the temperature. The compiler sees a number and is content.</p>
{run('newtype')}
<h3>A number that knows what it is</h3>
<p><code>struct Kg(f64)</code> is a struct with a single field without a name. This is called a newtype, a new type around an old one. <code>Pounds</code> is a second. Inside both there is an <code>f64</code>, and they take up exactly as much room as an <code>f64</code>. When the program runs, nothing is left of the wrapping.</p>
<p>For the compiler, though, they are two different things. You get from one to the other only via the conversion, and this is written down in a single place, with the right factor. 22,300 pounds are 10,115 kilograms. You can check it: 22,300 times 0.4536 is 10,115. Needed were more than 22,000, so the answer is false, and the aeroplane stays on the ground.</p>
{run('newtypefail')}
<h3>The mistake that does not build</h3>
<p>In the second program somebody passes the pounds directly. It does not even come to a run.</p>
{compiler('error E0308: mismatched types, expected Kg, found Pounds. A newtype costs nothing at run time, it is the same f64 in memory, but the compiler keeps the units apart.')}
<p>"Expected <code>Kg</code>, found <code>Pounds</code>". This is the sentence that nobody said in 1983. It comes while you are writing, on your own screen, and not at a height of 12,000 metres.</p>
<h3>Where it pays</h3>
<p>You do not have to wrap up each number. Three cases have proved themselves.</p>
<p>Units: euros and cents, seconds and milliseconds, metres and feet. Identifiers: <code>CustomerId(u64)</code> and <code>OrderId(u64)</code>, because <code>delete(order, customer)</code> and <code>delete(customer, order)</code> look so similar. And things that were checked: an <code>Email</code> that you only get if there is an at sign in it. Whoever has an <code>Email</code> in their hand no longer needs to check.</p>
<p>What it costs: a few lines, and now and then a <code>.0</code> to get at the content. If you find that you write <code>.0</code> everywhere, you are lacking a method on the type. Give it one that does what you want to do with the number.</p>
''', kw=['newtype', 'type safety', 'units', 'Gimli Glider', 'E0308', 'zero cost'])

K.lesson('builder', 'Builders and good defaults', f'''
<h3>Ordering a sandwich</h3>
<p>At a good counter you do not have to say everything. &ldquo;A cheese roll&rdquo; is enough, and it comes with butter and in white bread, because this is how most people want it. If you want something else, you say it: &ldquo;with mustard, and dark bread, please&rdquo;. The order in which you say this does not matter. At the end you say &ldquo;that&rsquo;s all&rdquo;, and only then does somebody begin with the work.</p>
<p>A function with eight arguments is the opposite. <code>connect("api", 443, true, 30, 0, false, None, true)</code>. Nobody knows what the third <code>true</code> means, and the one who wants to change only the last thing has to know all the ones before it.</p>
{run('builder')}
<h3>Names for each wish</h3>
<p><code>Request::to("https://…")</code> takes the one thing that is always necessary. The rest has a value that fits most of the time: GET, 30 seconds, no repeats. Then you say what you want differently, each wish with its name, and <code>build()</code> is the &ldquo;that&rsquo;s all&rdquo;.</p>
<p>Each method takes the builder, changes one field and hands it back. This is why you can hang them on one after the other. Look at the header line: <code>fn timeout(mut self, secs: u32) -&gt; Self</code>. It takes <code>self</code> whole and gives it back whole. Nothing is copied while this happens, since moving is cheap.</p>
<p>The output shows two requests. In the first everything was chosen, 5 seconds and 3 repeats. In the second nothing, so 30 and 0.</p>
<h3>The check at the end</h3>
<p>The third request has an address with <code>http</code> and gets turned down. <code>build</code> returns a <code>Result</code>. This is the right place for it, because only at the end are all the wishes known. &ldquo;Repeats without a time limit&rdquo; can only be recognised as nonsense when both have been said.</p>
<p>So whoever holds a finished <code>Request</code> in their hand knows that it is in order. The unfinished one is called <code>RequestBuilder</code> and cannot be sent. Two types again, and two different keys.</p>
{table(['Habit', 'Example'], [
    ['Derive common traits', '<code>#[derive(Debug, Clone, PartialEq, Default)]</code>'],
    ['Constructors are called new', '<code>Config::new()</code>, <code>with_capacity</code>'],
    ['Conversions follow names', '<code>as_</code> is cheap, <code>to_</code> copies, <code>into_</code> consumes'],
    ['Getters have no get_ prefix', '<code>user.name()</code>'],
    ['Accept borrowed or generic inputs', '<code>impl AsRef&lt;str&gt;</code>, <code>&amp;[T]</code>'],
])}
<h3>When not to</h3>
<p>If a struct has three fields and all are necessary, write a <code>new</code> with three arguments. A builder would be 40 lines for nothing. If only the default values are missing, then <code>#[derive(Default)]</code> is often enough:</p>
<p><code>Settings {{ retries: 3, ..Default::default() }}</code> reads &ldquo;three repeats, and the rest as usual&rdquo;. The two dots take over all the other fields. This works as long as the fields are public and there is nothing to check.</p>
<p>And if you want a builder but not the typing, there are the packages <code>bon</code> and <code>derive_builder</code>, which write it out for you from the struct.</p>
''', kw=['builder pattern', 'Default', 'API guidelines', 'naming', 'derive', 'constructor'])

K.lesson('typestate', 'Typestate: states the compiler checks', f'''
<h3>The ticket for the cloakroom</h3>
<p>At a swimming pool you first pay, and then you get a wristband that opens the turnstile. You cannot go through the turnstile without having paid, and not because someone is watching. You simply have nothing that would open it.</p>
<p>An ordinary program does it with a watchman. The order has a field <code>paid: bool</code>, and <code>ship</code> first checks whether it is true. If somebody forgets the check in one of seven places, unpaid parcels go out. It also has to say what happens if not, so an error that somebody has to handle.</p>
<p>With the pattern in this section the check is not needed at all.</p>
{run('typestate')}
<h3>Three types for one order</h3>
<p><code>Order&lt;Unpaid&gt;</code>, <code>Order&lt;Paid&gt;</code> and <code>Order&lt;Shipped&gt;</code> are three different types. <code>pay</code> exists only on the first, <code>ship</code> only on the second, <code>track</code> only on the third. And <code>pay</code> takes <code>self</code> whole and gives back an <code>Order&lt;Paid&gt;</code>. The unpaid one no longer exists after that. You cannot pay twice, because what you would need for it is gone.</p>
<p><code>Unpaid</code> and <code>Paid</code> are empty structs. They contain nothing and take up nothing. The program shows it: the whole order has 4 bytes, just for the number 42. The state is in no field at all. It is only in the head of the compiler, and when the program runs it has disappeared. Safer than a <code>bool</code> and one byte cheaper.</p>
<p>So that the compiler does not complain about an unused type parameter, there is <code>PhantomData&lt;S&gt;</code>. It is a field that says: &ldquo;I have something to do with S, but I do not store one.&rdquo;</p>
{viz('rstypestate')}
<h3>Trying out the order</h3>
<p>In the animation there is a text field that begins with &ldquo;Order::new(42) then&rdquo;, and behind it you write the steps. With <code>pay, ship, track</code> it goes through. Write <code>ship</code> first, and it stops at the first step, because there is no such method on <code>Order&lt;Unpaid&gt;</code>. Try <code>pay, cancel</code> and <code>pay, ship, cancel</code> as well, and look at which state each one is allowed in. At every step you see which methods the type has at this moment.</p>
{run('typestatefail')}
{compiler('error E0599: no method named ship found for struct Order&lt;Unpaid&gt;. The method exists, but only for Order&lt;Paid&gt;. The note says so, which tells you exactly which step is missing.')}
<h3>Reading the message</h3>
<p>E0599 says that there is no method <code>ship</code> for <code>Order&lt;Unpaid&gt;</code>, and further down it says that there is one for <code>Order&lt;Paid&gt;</code>. This is nearly a sentence for people: &ldquo;You have to pay first.&rdquo;</p>
<p>And in your editor it is even nicer. If you type a dot after an unpaid order, <code>ship</code> is not in the list. Whoever uses your code for the first time sees only what is possible at the moment. They do not need any instructions for the order of things.</p>
<h3>Where it has its limits</h3>
<p>This works if the order of the steps is fixed when you write the program. If the state comes out of a database, the compiler does not know it. It only knows &ldquo;some order&rdquo;. Then an <code>enum</code> with the states and a <code>match</code> is the right thing. Many programs have both: the <code>enum</code> at the edge, where the data comes in, and the types inside, where work is done with it.</p>
<p>Three states are pleasant, ten with thirty transitions are torture, since each function has to say for which of them it is there. So keep it for the places where a mix-up is expensive: connections, payments, permissions.</p>
''', kw=['typestate', 'PhantomData', 'state machine', 'E0599', 'invalid states', 'zero sized types'])

K.lesson('convert', 'Conversions and clean up', f'''
<h3>Changing money</h3>
<p>If you go from India to Nepal, you change money at a counter. It is always possible, there is a rate and you get something. If you hand over a voucher from a supermarket, the counter turns it down.</p>
<p>Rust has these two sorts of changing. <code>From</code> is for what always works. <code>TryFrom</code> is for what may be turned down, and it returns a <code>Result</code>. There is also <code>FromStr</code> for everything that begins as text, and it is behind each <code>parse</code>.</p>
{run('convert')}
<h3>Percent that are really percent</h3>
<p><code>Percent::try_from(75)</code> works, 140 does not. &ldquo;30%&rdquo; as a text works too, &ldquo;lots&rdquo; does not, because it is not a number. In the end <code>u8::from</code> turns the 7 percent back into an ordinary number, and this always works.</p>
<p>The check stands in one place, and there is no other way to a <code>Percent</code>. The field is private. So anywhere in the program where a <code>Percent</code> appears, it is between 0 and 100, and no function has to ask again. There is a phrase for this among Rust people: do not check, but turn into a type that proves the check.</p>
<p>If you write <code>From</code>, you get <code>Into</code> for free. That is why functions like to have <code>impl Into&lt;String&gt;</code> as an argument. The caller may then pass a <code>&amp;str</code> or a <code>String</code>, whatever they have.</p>
{run('raii')}
<h3>Tidying up that nobody forgets</h3>
<p>The last pattern is one you have been using all along. When a value ends, its <code>drop</code> is called. The guard for the lock on a file, the one for the database connection, the <code>MutexGuard</code> from the threads chapter: they all give something back at the end.</p>
<p>The program calls a function twice. Once everything goes well, once it leaves early because of an error. Look at the output. Both times both things are tidied up, first the file lock and then the connection, in the reverse order of how they came. Nobody wrote a line for this in the error path. In other languages you would write a <code>finally</code> for it, and whoever forgets it finds out months later that the connections are running out.</p>
<p>If you want something like this for a small task, you do not need a type of your own. The package <code>scopeguard</code> has a <code>defer!</code>.</p>
{ladder(
    '<p>Give different meanings different types. The compiler then keeps them apart.</p>',
    '<p>Builders for many options, derive common traits, follow naming rules.</p>',
    '<p>Typestate moves state checks to compile time. From, TryFrom and FromStr make conversions standard. Drop guards clean up on every path.</p>',
    '<p>Seal traits to stop outside impls, use #[non_exhaustive] to add fields without breaking users, and keep public APIs small. Read the Rust API Guidelines checklist before publishing a crate.</p>')}
<h3>What it costs and what it saves</h3>
<p>Let us take a team of five with a program of 40,000 lines. For newtypes, conversions and one or two typestates about 600 lines are added. At a leisurely 100 lines a day this is six days of work.</p>
<p>On the other side there are the mix-ups. Suppose one reaches the customers every two months, and finding, repairing and explaining takes two days for two people. That is 24 days a year. If the types catch two thirds of them, it saves 16. After about half a year the effort has been earned back, and after that you win each month.</p>
<p>The calculation is only a guess, of course. What it shows is which side is heavier. It would look different with a program of 400 lines that you alone use for a week. There an <code>f64</code> is quite all right.</p>
<h3>A second example: the medicine cupboard in Mbarara</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ruth Kyomuhendo runs the pharmacy of a hospital for children in Mbarara, in the south-west of Uganda. With children the dose depends on the weight. For a certain medicine it is 15 milligrams per kilogram, and the syrup contains 24 milligrams in each millilitre.</p>
<p>The old spreadsheet had three columns with numbers, and in the second line somebody had once swapped weight and age. A child of 4 years with 16 kilograms became one of 16 years with 4 kilograms. A nurse noticed that the amount looked too small. It went well, but Ruth did not want to leave it to luck.</p>
<p>Her nephew Brian wrote a little program for the tablets in the wards. He began with what Ruth had told him and made a type of each noun: <code>Kilograms</code>, <code>Milligrams</code>, <code>Millilitres</code>, <code>MgPerKg</code>, <code>MgPerMl</code>. Then he wrote down only the calculations that make sense. Kilograms times milligrams per kilogram gives milligrams. Milligrams divided by milligrams per millilitre gives millilitres. For everything else there is no operator. Whoever tries to add kilograms and milligrams gets a message and no number.</p>
<p>For the child it comes to 16 times 15, so 240 milligrams, and divided by 24 that is 10 millilitres.</p>
<p>For the weight he used <code>TryFrom</code>. Below 1 and above 80 kilograms it says that this has to be checked, because in this hospital there is nobody like that. The 4 kilograms of the swapped line would still have got through. Ruth pointed this out to him when they tested it. So he added a second check that needs both, the weight and the age, and it asks if the two do not fit together.</p>
<p>Then came the order of things. An amount that has been calculated is a <code>Dose&lt;Calculated&gt;</code>. Only when a second person has entered their initials does it become a <code>Dose&lt;Checked&gt;</code>, and only this one has the method that prints the label. Ruth had been demanding this rule on paper for years. On busy nights it was skipped. Now there was no button for it.</p>
<p>What she liked best was something Brian had not planned. When a new syrup with 48 milligrams per millilitre came, he changed one number, and everything else followed. In the old spreadsheet the 24 had been in 60 cells.</p>
<h3>A wrong belief: more types make code complicated</h3>
<p>People who come from Python or JavaScript often say this. They see <code>Kg</code>, <code>Pounds</code>, <code>Percent</code>, <code>Order&lt;Paid&gt;</code> and think of offices where you need a form for each form.</p>
<p>But the complication was already there. That there are two units, that a percentage has limits, that you pay before you ship: this is true whether you write it down or not. Without types it is in people&rsquo;s heads, in a comment, in a document on a drive. With types it is at the place where the mistake would happen, and it is checked thousands of times a day by a machine that never gets tired.</p>
<p>It becomes complicated only when you make types for things that nobody can mix up. The test is easy. Ask yourself which mix-up this type prevents. If you cannot think of one, leave it out.</p>
''', kw=['From', 'Into', 'TryFrom', 'FromStr', 'Drop', 'RAII', 'guard', 'non_exhaustive'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>A newtype gives a number its meaning. A builder gives each wish a name and checks once at the end. Typestate lets only those steps exist that are possible right now. <code>From</code> and <code>TryFrom</code> are the counters through which data comes in, and <code>Drop</code> tidies up on every way out. All of them follow one idea: make the wrong thing impossible to write.</p>
<p>Something for today: look for a function in one of your programs that takes two arguments of the same type. Swap them at one place where it is called, and see whether anything stops you. Then make a newtype out of one of them and try the same thing again.</p>
{recap([
    '<b>Newtypes</b> give meaning to plain values at zero cost.',
    '<b>Builders</b> handle many options with defaults and one check.',
    '<b>Typestate</b> makes wrong orders of steps a compile error.',
    '<b>From, TryFrom, FromStr</b> are the standard conversions.',
    '<b>Drop guards</b> (RAII) clean up on every path.'],
    'Pro level 5.3: no_std and embedded Rust.')}
{files('Three tasks: a temperature newtype, a checked Percent, and a validated builder.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is a newtype?', ['A new keyword', 'A struct with one field that gives a plain value its own type', 'A generic', 'A trait'], 1, 'Wrapper.', 'struct Kg(f64).')
K.quiz('e', 'Does a newtype cost memory or speed?', ['Yes, a lot', 'No, it is the same value in memory', 'Only in debug', 'Only on the heap'], 1, 'Zero cost.', 'Only the compiler sees it.')
K.quiz('e', 'Which trait makes "30".parse::<T>() work?', ['From', 'FromStr', 'Display', 'Default'], 1, 'FromStr.', 'parse calls it.')
K.quiz('m', 'When should you implement TryFrom instead of From?', ['Never', 'When the conversion can fail', 'For strings only', 'For numbers only'], 1, 'Can fail.', 'It returns a Result.')
K.quiz('m', 'If you implement From<A> for B, what do you get for free?', ['Nothing', 'a.into() giving a B', 'Clone', 'Debug'], 1, 'Into.', 'Implement From, not Into.')
K.quiz('m', 'What is the builder pattern good for?', ['Speed', 'Structs with many optional settings', 'Threads', 'Errors only'], 1, 'Many options.', 'Readable and checked.')
K.quiz('m', 'What does PhantomData<State> cost in memory?', ['8 bytes', '0 bytes', 'One pointer', 'Depends on State'], 1, 'Zero.', 'It only marks the type.')
K.quiz('h', 'With typestate, what happens if you call ship on an unpaid order?', ['A panic', 'A compile error, the method does not exist for that state', 'It ships anyway', 'It returns Err'], 1, 'E0599.', 'Checked before running.')
K.quiz('h', 'When does a Drop guard run its clean up?', ['Only on success', 'When it goes out of scope on every path, including early returns', 'Never', 'Only on panic'], 1, 'Every path.', 'That is RAII.')
K.quiz('h', 'By the API guidelines, what does into_ in a method name signal?', ['A cheap view', 'It consumes self', 'A copy', 'A getter'], 1, 'Consumes.', 'as_ is cheap, to_ copies.')
K.quiz('x', 'Which units were mixed up on the Gimli Glider in 1983?', ['Miles and kilometres', 'Pounds and kilograms', 'Litres and gallons', 'Feet and metres'], 1, 'Pounds and kilograms.', 'It ran out of fuel and glided to Gimli.')

K.calc('e', '22300 pounds is how many kg? (1 lb = 0.453592 kg, round to whole)', '10115', 'Multiply.', ['22300 × 0.453592.', '10115.1.', eq('about 10115 kg')], check=10115)
K.calc('e', 'Size of Order<Shipped> with one u32 field and a PhantomData?', '4', 'PhantomData is 0.', ['u32 is 4 bytes.', 'Plus 0.', eq('4 bytes')], check=4)
K.calc('m', 'The builder sets timeout 5 and retries 3. Which default timeout would it use if you skipped timeout?', '30', 'unwrap_or(30).', ['Not set means None.', 'The default is 30.', eq('30 seconds')], check=30)
K.calc('m', 'In the raii example, how many clean up lines print over both calls?', '4', 'Two guards each.', ['2 per call.', '2 calls.', eq('4')], check=4)
K.calc('h', 'Order states Unpaid, Paid, Shipped. How many of the 3 × 3 ordered pairs of states are allowed single steps?', '2', 'Only forward moves.', ['Unpaid to Paid.', 'Paid to Shipped.', eq('2')], check=2)
K.calc('h', 'A fuel need of 22300 kg was filled as 22300 pounds. What fraction of the needed fuel was on board? Round to 2 decimals.', '0.45', 'lb to kg ratio.', ['22300 lb = 10115 kg.', '10115 / 22300.', eq('about 0.45, less than half')], check=0.45)

K.assign('temp', 'e', 'A temperature newtype',
         '<p>Implement <code>From&lt;Fahrenheit&gt; for Celsius</code> using C = (F − 32) × 5 / 9, rounded to 1 decimal place. <code>to_c</code> is given.</p>',
         '''
#[derive(Debug, Clone, Copy)]
struct Fahrenheit(f64);
#[derive(Debug, Clone, Copy, PartialEq)]
struct Celsius(f64);

impl From<Fahrenheit> for Celsius {
    fn from(f: Fahrenheit) -> Celsius {
        todo!()
    }
}

fn to_c(f: f64) -> f64 {
    let c: Celsius = Fahrenheit(f).into();
    c.0
}
''', [('to_c(212.0)', '100.0'), ('to_c(32.0)', '0.0'), ('to_c(98.6)', '37.0'), ('to_c(-40.0)', '-40.0')],
         '''
#[derive(Debug, Clone, Copy)]
struct Fahrenheit(f64);
#[derive(Debug, Clone, Copy, PartialEq)]
struct Celsius(f64);

impl From<Fahrenheit> for Celsius {
    fn from(f: Fahrenheit) -> Celsius {
        let c = (f.0 - 32.0) * 5.0 / 9.0;
        Celsius((c * 10.0).round() / 10.0)
    }
}

fn to_c(f: f64) -> f64 {
    let c: Celsius = Fahrenheit(f).into();
    c.0
}
''', 'Apply the formula to f.0, then round with (c × 10).round() / 10.', '<p>Implementing From gave us into for free in to_c.</p>')
K.assign('percent', 'm', 'A checked Percent',
         '<p>Implement <code>TryFrom&lt;i32&gt; for Percent</code> accepting 0 to 100, with the error text "X is out of range". Then implement <code>FromStr</code> accepting text like "45" or "45%". <code>check</code> is given.</p>',
         '''
use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Percent(u8);

impl TryFrom<i32> for Percent {
    type Error = String;
    fn try_from(v: i32) -> Result<Self, String> {
        todo!()
    }
}

impl FromStr for Percent {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        todo!()
    }
}

fn check(s: &str) -> Result<u8, String> {
    s.parse::<Percent>().map(|p| p.0)
}
''', [('check("45%")', 'Ok(45)'), ('check("100")', 'Ok(100)'), ('check("140")', 'Err("140 is out of range")'), ('check("abc").is_err()', 'true')],
         '''
use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Percent(u8);

impl TryFrom<i32> for Percent {
    type Error = String;
    fn try_from(v: i32) -> Result<Self, String> {
        if (0..=100).contains(&v) {
            Ok(Percent(v as u8))
        } else {
            Err(format!("{v} is out of range"))
        }
    }
}

impl FromStr for Percent {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, String> {
        let n: i32 = s.trim_end_matches('%').parse().map_err(|_| format!("{s} is not a number"))?;
        Percent::try_from(n)
    }
}

fn check(s: &str) -> Result<u8, String> {
    s.parse::<Percent>().map(|p| p.0)
}
''', 'trim_end_matches removes the %, parse gives an i32, then reuse try_from.', '<p>FromStr calling TryFrom means the range rule lives in exactly one place.</p>')
K.assign('build', 'h', 'A validated builder',
         '<p>Finish <code>PizzaBuilder</code>. <code>size</code> must be 20, 25 or 30, toppings at most 4, and build returns Err("bad size") or Err("too many toppings"). Default size is 25. <code>order</code> is given.</p>',
         '''
#[derive(Debug)]
struct Pizza {
    size: u8,
    toppings: Vec<String>,
}

#[derive(Default)]
struct PizzaBuilder {
    size: Option<u8>,
    toppings: Vec<String>,
}

impl PizzaBuilder {
    fn size(mut self, s: u8) -> Self {
        todo!()
    }
    fn topping(mut self, t: &str) -> Self {
        todo!()
    }
    fn build(self) -> Result<Pizza, String> {
        todo!()
    }
}

fn order(size: Option<u8>, tops: &[&str]) -> Result<(u8, usize), String> {
    let mut b = PizzaBuilder::default();
    if let Some(s) = size {
        b = b.size(s);
    }
    for t in tops {
        b = b.topping(t);
    }
    b.build().map(|p| (p.size, p.toppings.len()))
}
''', [('order(None, &["cheese"])', 'Ok((25, 1))'), ('order(Some(30), &[])', 'Ok((30, 0))'), ('order(Some(12), &[])', 'Err("bad size")'), ('order(None, &["a", "b", "c", "d", "e"])', 'Err("too many toppings")')],
         '''
#[derive(Debug)]
struct Pizza {
    size: u8,
    toppings: Vec<String>,
}

#[derive(Default)]
struct PizzaBuilder {
    size: Option<u8>,
    toppings: Vec<String>,
}

impl PizzaBuilder {
    fn size(mut self, s: u8) -> Self {
        self.size = Some(s);
        self
    }
    fn topping(mut self, t: &str) -> Self {
        self.toppings.push(t.to_string());
        self
    }
    fn build(self) -> Result<Pizza, String> {
        let size = self.size.unwrap_or(25);
        if ![20, 25, 30].contains(&size) {
            return Err("bad size".to_string());
        }
        if self.toppings.len() > 4 {
            return Err("too many toppings".to_string());
        }
        Ok(Pizza { size, toppings: self.toppings })
    }
}

fn order(size: Option<u8>, tops: &[&str]) -> Result<(u8, usize), String> {
    let mut b = PizzaBuilder::default();
    if let Some(s) = size {
        b = b.size(s);
    }
    for t in tops {
        b = b.topping(t);
    }
    b.build().map(|p| (p.size, p.toppings.len()))
}
''', 'Setters store and return self. build picks defaults, checks the rules, then makes the Pizza.', '<p>All the rules live in build, so a Pizza can never exist in an invalid shape.</p>')

K.must('Newtypes', 'struct Kg(f64): different meanings, different types, zero cost.')
K.must('Builders', 'Many optional settings, chained setters, one checked build.')
K.must('Typestate', 'State in the type with PhantomData. Wrong order is a compile error.')
K.must('Conversions', 'From (gives Into), TryFrom for checks, FromStr for parse, AsRef for flexible inputs.')
K.must('RAII', 'Drop guards clean up on every path. Follow the Rust API Guidelines.')

T = K.topic(
    slug='rs-design', topic='rs-design', step=(1, 'Expert Rust', 'rs-x1', 'Speed, design, small devices and the newest features.', 'Pro'),
    title='Idiomatic design patterns', short='Design', badge='5.2', minutes=50,
    lead='Use the type system to prevent bugs: newtypes for units, builders for many options, typestate for steps that must happen in order, standard conversions and RAII guards.',
    desc='Rust design patterns, idiomatic Rust, newtype, builder, typestate, PhantomData, From, Into, TryFrom, FromStr, Drop, RAII, API guidelines, make invalid states unrepresentable, Gimli Glider',
    summary='Newtype, builder, typestate, conversions, RAII.',
    keywords=['newtype', 'builder', 'typestate', 'From', 'TryFrom', 'RAII'],
    recap='<p>Idiomatic Rust lets types carry the rules: newtypes keep units apart, typestate orders the steps, builders check options, and Drop guards always clean up.</p>',
    added='2026-12-04')
