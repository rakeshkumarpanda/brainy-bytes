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
{talk('Good Rust code uses the type system to make mistakes impossible, not just unlikely. If two numbers mean different things, give them different types. If an action is only allowed in a certain state, make it only exist in that state. Then the compiler checks your rules every time anyone changes the code, for free, forever.')}
{scene('The Gimli Glider', '<p>On 23 July 1983 an Air Canada Boeing 767 ran out of fuel halfway between Montreal and Edmonton. Canada was switching to metric, and the ground crew worked out the fuel using pounds where kilograms were needed, so the plane carried less than half the fuel it should have. The pilots glided it to a landing at an old air base in Gimli, and everyone survived. To a program both values are just numbers. A Kg type and a Pounds type make that mix up a compile error.</p>')}
{run('newtype')}
{run('newtypefail')}
{compiler('error E0308: mismatched types, expected Kg, found Pounds. A newtype costs nothing at run time, it is the same f64 in memory, but the compiler keeps the units apart.')}
''', kw=['newtype', 'type safety', 'units', 'Gimli Glider', 'E0308', 'zero cost'])

K.lesson('builder', 'Builders and good defaults', f'''
{talk('When a struct has many settings, most with sensible defaults, a constructor with eight arguments is hard to read and easy to get wrong. The builder pattern lets callers set only what they care about, in any order, with names, and checks everything in one build step. You see it in reqwest, clap, tokio and many more.')}
{run('builder')}
{table(['Habit', 'Example'], [
    ['Derive common traits', '<code>#[derive(Debug, Clone, PartialEq, Default)]</code>'],
    ['Constructors are called new', '<code>Config::new()</code>, <code>with_capacity</code>'],
    ['Conversions follow names', '<code>as_</code> is cheap, <code>to_</code> copies, <code>into_</code> consumes'],
    ['Getters have no get_ prefix', '<code>user.name()</code>'],
    ['Accept borrowed or generic inputs', '<code>impl AsRef&lt;str&gt;</code>, <code>&amp;[T]</code>'],
])}
''', kw=['builder pattern', 'Default', 'API guidelines', 'naming', 'derive', 'constructor'])

K.lesson('typestate', 'Typestate: states the compiler checks', f'''
{talk('An order must be paid before it is shipped. A normal program stores the state in a field and checks it at run time, and someone eventually forgets the check. With typestate, the state is part of the type: Order of Unpaid only has pay, Order of Paid only has ship. Each step consumes the old value and returns the new one, so you cannot even hold an unpaid order and call ship on it.')}
{run('typestate')}
{viz('rstypestate')}
{run('typestatefail')}
{compiler('error E0599: no method named ship found for struct Order&lt;Unpaid&gt;. The method exists, but only for Order&lt;Paid&gt;. The note says so, which tells you exactly which step is missing.')}
''', kw=['typestate', 'PhantomData', 'state machine', 'E0599', 'invalid states', 'zero sized types'])

K.lesson('convert', 'Conversions and clean up', f'''
{talk('Rust has standard traits for converting values, and using them makes your types feel built in. From for conversions that cannot fail, which gives into for free. TryFrom when the value must be checked. FromStr so parse works. And Drop for clean up: a guard value releases its resource when it goes out of scope, on every path, including early returns and panics. This is called RAII.')}
{run('convert')}
{run('raii')}
{ladder(
    '<p>Give different meanings different types. The compiler then keeps them apart.</p>',
    '<p>Builders for many options, derive common traits, follow naming rules.</p>',
    '<p>Typestate moves state checks to compile time. From, TryFrom and FromStr make conversions standard. Drop guards clean up on every path.</p>',
    '<p>Seal traits to stop outside impls, use #[non_exhaustive] to add fields without breaking users, and keep public APIs small. Read the Rust API Guidelines checklist before publishing a crate.</p>')}
''', kw=['From', 'Into', 'TryFrom', 'FromStr', 'Drop', 'RAII', 'guard', 'non_exhaustive'])

K.lesson('recap', 'Chapter summary', f'''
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
