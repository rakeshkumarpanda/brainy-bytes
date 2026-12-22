# Memory and concurrency 3.7: procedural macros in depth. Follows The Rust Reference (procedural macros: derive,
# attribute and function-like, the proc-macro crate type, TokenStream), The Rust Programming Language chapter 20.5,
# the syn 2 docs (DeriveInput, Data, Fields, ItemFn, LitStr, parse_macro_input!, parse_quote!, Error::new_spanned and
# to_compile_error), the quote docs (#var interpolation and #( )* repetition), proc-macro2 (for unit tests outside the
# compiler), the trybuild crate (compile-fail tests) and cargo-expand. The workspace below is built and run with cargo
# 1.100.1 when the page is built (syn 2.0.119, quote 1.0.47, proc-macro2 1.0.107), so every output is real.
import os
import re
import subprocess
import tempfile
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, see

chapter('rs-proc-macros')
K = RKit()

WTOML = r'''[workspace]
members = ["shop", "shop-macros"]
resolver = "3"'''

MTOML = r'''[package]
name = "shop-macros"
version = "0.1.0"
edition = "2024"

[lib]
proc-macro = true

[dependencies]
syn = { version = "2", features = ["full"] }
quote = "1"
proc-macro2 = "1"'''

ATOML = r'''[package]
name = "shop"
version = "0.1.0"
edition = "2024"

[dependencies]
shop-macros = { path = "../shop-macros" }'''

LIB = r'''use proc_macro::TokenStream;
use quote::quote;
use syn::{Data, DeriveInput, Fields, ItemFn, LitStr, parse_macro_input};

/// #[derive(Describe)] writes `fn describe(&self) -> String` that lists every field.
#[proc_macro_derive(Describe)]
pub fn derive_describe(input: TokenStream) -> TokenStream {
    let ast = parse_macro_input!(input as DeriveInput);
    describe_impl(ast).unwrap_or_else(|e| e.to_compile_error()).into()
}

// The real work uses proc_macro2 types, so it can run in normal unit tests
fn describe_impl(ast: DeriveInput) -> syn::Result<proc_macro2::TokenStream> {
    let name = &ast.ident;
    let Data::Struct(data) = &ast.data else {
        return Err(syn::Error::new_spanned(name, "Describe only works on structs"));
    };
    let Fields::Named(fields) = &data.fields else {
        return Err(syn::Error::new_spanned(name, "Describe needs named fields"));
    };

    let names: Vec<_> = fields.named.iter().map(|f| f.ident.as_ref().unwrap()).collect();
    let labels: Vec<String> = names.iter().map(|n| n.to_string()).collect();

    Ok(quote! {
        impl #name {
            pub fn describe(&self) -> String {
                let mut s = String::from(stringify!(#name));
                s.push_str(" {");
                #( s.push_str(&format!(" {}={:?}", #labels, self.#names)); )*
                s.push_str(" }");
                s
            }
        }
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use syn::parse_quote;

    #[test]
    fn writes_one_line_per_field() {
        let input: DeriveInput = parse_quote! { struct Point { x: i32, y: i32 } };
        let out = describe_impl(input).unwrap().to_string();
        assert!(out.starts_with("impl Point"));
        assert_eq!(out.matches("push_str (& format !").count(), 2);
    }

    #[test]
    fn rejects_enums() {
        let input: DeriveInput = parse_quote! { enum Size { Small, Large } };
        let err = describe_impl(input).unwrap_err();
        assert_eq!(err.to_string(), "Describe only works on structs");
    }
}

/// #[timed] wraps a function body and prints how long it took.
#[proc_macro_attribute]
pub fn timed(_attr: TokenStream, item: TokenStream) -> TokenStream {
    let f = parse_macro_input!(item as ItemFn);
    let vis = &f.vis;
    let sig = &f.sig;
    let body = &f.block;
    let label = sig.ident.to_string();
    quote! {
        #vis #sig {
            let __start = std::time::Instant::now();
            let __result = (|| #body)();
            eprintln!("[timed] {} took {:?}", #label, __start.elapsed());
            __result
        }
    }
    .into()
}

/// pin!("110001") checks an Indian PIN code while compiling and turns it into a u32.
#[proc_macro]
pub fn pin(input: TokenStream) -> TokenStream {
    let lit = parse_macro_input!(input as LitStr);
    let text = lit.value();
    let ok = text.len() == 6 && text.bytes().all(|b| b.is_ascii_digit()) && !text.starts_with('0');
    if !ok {
        return syn::Error::new(lit.span(), format!("\"{text}\" is not a valid PIN code: use 6 digits that do not start with 0"))
            .to_compile_error()
            .into();
    }
    let n: u32 = text.parse().unwrap();
    quote!(#n).into()
}'''

MAIN = r'''use shop_macros::{Describe, pin, timed};

#[derive(Describe)]
struct Order {
    id: u32,
    item: String,
    paid: bool,
}

#[derive(Describe)]
struct Point {
    x: i32,
    y: i32,
}

#[timed]
fn total(prices: &[u32]) -> u32 {
    prices.iter().sum()
}

fn main() {
    let o = Order { id: 7, item: "masala dosa".into(), paid: true };
    println!("{}", o.describe());
    println!("{}", Point { x: 3, y: -1 }.describe());

    let t = total(&[120, 45, 80]);
    println!("total = {t}");

    const DELHI: u32 = pin!("110001");
    println!("PIN as a number: {DELHI}");
}'''

BAD = r'''use shop_macros::{Describe, pin};

#[derive(Describe)]
enum Size {
    Small,
    Large,
}

fn main() {
    let home = pin!("01234");
    println!("{home}");
}'''

PART_D = r'''use proc_macro::TokenStream;
use quote::quote;
use syn::{Data, DeriveInput, Fields, ItemFn, LitStr, parse_macro_input};

/// #[derive(Describe)] writes `fn describe(&self) -> String` that lists every field.
#[proc_macro_derive(Describe)]
pub fn derive_describe(input: TokenStream) -> TokenStream {
    let ast = parse_macro_input!(input as DeriveInput);
    describe_impl(ast).unwrap_or_else(|e| e.to_compile_error()).into()
}

// The real work uses proc_macro2 types, so it can run in normal unit tests
fn describe_impl(ast: DeriveInput) -> syn::Result<proc_macro2::TokenStream> {
    let name = &ast.ident;
    let Data::Struct(data) = &ast.data else {
        return Err(syn::Error::new_spanned(name, "Describe only works on structs"));
    };
    let Fields::Named(fields) = &data.fields else {
        return Err(syn::Error::new_spanned(name, "Describe needs named fields"));
    };

    let names: Vec<_> = fields.named.iter().map(|f| f.ident.as_ref().unwrap()).collect();
    let labels: Vec<String> = names.iter().map(|n| n.to_string()).collect();

    Ok(quote! {
        impl #name {
            pub fn describe(&self) -> String {
                let mut s = String::from(stringify!(#name));
                s.push_str(" {");
                #( s.push_str(&format!(" {}={:?}", #labels, self.#names)); )*
                s.push_str(" }");
                s
            }
        }
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use syn::parse_quote;

    #[test]
    fn writes_one_line_per_field() {
        let input: DeriveInput = parse_quote! { struct Point { x: i32, y: i32 } };
        let out = describe_impl(input).unwrap().to_string();
        assert!(out.starts_with("impl Point"));
        assert_eq!(out.matches("push_str (& format !").count(), 2);
    }

    #[test]
    fn rejects_enums() {
        let input: DeriveInput = parse_quote! { enum Size { Small, Large } };
        let err = describe_impl(input).unwrap_err();
        assert_eq!(err.to_string(), "Describe only works on structs");
    }
}'''

PART_A = r'''/// #[timed] wraps a function body and prints how long it took.
#[proc_macro_attribute]
pub fn timed(_attr: TokenStream, item: TokenStream) -> TokenStream {
    let f = parse_macro_input!(item as ItemFn);
    let vis = &f.vis;
    let sig = &f.sig;
    let body = &f.block;
    let label = sig.ident.to_string();
    quote! {
        #vis #sig {
            let __start = std::time::Instant::now();
            let __result = (|| #body)();
            eprintln!("[timed] {} took {:?}", #label, __start.elapsed());
            __result
        }
    }
    .into()
}'''

PART_F = r'''/// pin!("110001") checks an Indian PIN code while compiling and turns it into a u32.
#[proc_macro]
pub fn pin(input: TokenStream) -> TokenStream {
    let lit = parse_macro_input!(input as LitStr);
    let text = lit.value();
    let ok = text.len() == 6 && text.bytes().all(|b| b.is_ascii_digit()) && !text.starts_with('0');
    if !ok {
        return syn::Error::new(lit.span(), format!("\"{text}\" is not a valid PIN code: use 6 digits that do not start with 0"))
            .to_compile_error()
            .into();
    }
    let n: u32 = text.parse().unwrap();
    quote!(#n).into()
}'''


def workspace_runs():
    """Writes the workspace to a temporary folder and runs cargo. The target folder is kept between builds so syn
    compiles once. Returns (run lines, test lines, error lines)."""
    target = os.path.join(tempfile.gettempdir(), 'rust-build-cache', 'proc-macro-target')
    env = dict(os.environ, CARGO_TARGET_DIR=target)
    with tempfile.TemporaryDirectory() as d:
        for path, text in (('Cargo.toml', WTOML), ('shop-macros/Cargo.toml', MTOML), ('shop/Cargo.toml', ATOML),
                           ('shop-macros/src/lib.rs', LIB), ('shop/src/main.rs', MAIN)):
            os.makedirs(os.path.dirname(os.path.join(d, path)) or d, exist_ok=True)
            open(os.path.join(d, path), 'w').write(text + '\n')
        r = subprocess.run(['cargo', 'run', '-q', '-p', 'shop'], cwd=d, env=env, capture_output=True, text=True, timeout=600)
        if r.returncode:
            raise SystemExit('proc macro workspace failed:\n' + r.stderr)
        out = (r.stdout + r.stderr).strip('\n').split('\n')
        t = subprocess.run(['cargo', 'test', '-p', 'shop-macros'], cwd=d, env=env, capture_output=True, text=True, timeout=600)
        if t.returncode:
            raise SystemExit('proc macro tests failed:\n' + t.stdout + t.stderr)
        tests = [l for l in t.stdout.split('\n') if l.startswith(('running 2', 'test tests', 'test result: ok. 2'))]
        open(os.path.join(d, 'shop/src/main.rs'), 'w').write(BAD + '\n')
        b = subprocess.run(['cargo', 'build', '-q', '-p', 'shop'], cwd=d, env=env, capture_output=True, text=True, timeout=600)
        if not b.returncode:
            raise SystemExit('the bad input should not compile')
        bad = b.stderr.replace(d + '/', '').strip('\n').split('\n')
    return out, tests, bad


RUN, TESTS, BADOUT = workspace_runs()
if not any('masala dosa' in l for l in RUN) or len(TESTS) < 3:
    raise SystemExit('unexpected output: ' + repr(RUN) + repr(TESTS))

K.lesson('setup', 'A crate that writes code', f'''
{talk('A procedural macro is a Rust function that the compiler calls while it compiles your program. It receives your code as a TokenStream, a list of words and symbols, and gives back new tokens. It is like a tailor who takes your measurements and returns a finished shirt. Because the compiler has to load and run it, a procedural macro must live in its own crate, marked proc macro equals true. Almost every one uses two helper crates: syn, which reads tokens into a tree you can walk, and quote, which writes Rust code back as tokens. Below is a small workspace with a macro crate and an app that uses it.')}
{term(['$ cargo new --lib shop-macros', '$ cargo new shop', '$ cargo add syn --features full -p shop-macros', '$ cargo add quote proc-macro2 -p shop-macros', '$ cargo add shop-macros --path shop-macros -p shop'], 'Creating the two crates')}
{show('shop-macros/Cargo.toml', MTOML, {7: 'This line makes it a procedural macro crate.', 10: 'syn parses Rust code. The full feature adds functions and statements.', 11: 'quote turns Rust code with #holes into tokens.'}, 'toml')}
{show('shop/Cargo.toml', ATOML, {7: 'The app depends on the macro crate by path.'}, 'toml')}
{table(['Kind', 'Written as', 'Gets', 'Example in this chapter'], [
    ['Derive', '<code>#[proc_macro_derive(Name)]</code>', 'The struct or enum, and adds new items after it', '<code>#[derive(Describe)]</code>'],
    ['Attribute', '<code>#[proc_macro_attribute]</code>', 'The attribute arguments and the whole item, and replaces it', '<code>#[timed]</code>'],
    ['Function like', '<code>#[proc_macro]</code>', 'The tokens inside the brackets, and replaces the call', '<code>pin!("110001")</code>'],
])}
{see('rust', 'rs-macros', 'macro_rules! first', 'The macros chapter covers declarative macros, which are simpler and need no extra crate.')}
''', kw=['procedural macro', 'proc-macro crate', 'proc-macro = true', 'TokenStream', 'syn', 'quote', 'proc-macro2', 'workspace'])

K.lesson('derive', 'Writing a derive macro', f'''
{talk('Our derive macro, Describe, adds a describe method to any struct, listing each field and its value. Step through the animation first: the macro receives tokens, syn builds a tree with the name and the fields, and quote writes an impl block with one line per field. In quote, a hash sign followed by a name is a hole that is filled with a value, and hash bracket star repeats a piece once for each item, the same idea as dollar bracket star in macro rules.')}
{viz('rstokens')}
{show('shop-macros/src/lib.rs (the derive part)', PART_D, {3: 'syn parses Rust code, quote writes it.', 6: 'Marks the function as a derive macro named Describe.', 8: 'syn turns the token stream into a DeriveInput tree.', 13: 'The real work uses proc_macro2 types, so unit tests can call it.', 15: 'Only structs are accepted. Anything else becomes a compile error.', 16: 'new_spanned points the error at the name the user wrote.', 22: 'Collect the field names.', 25: 'quote! writes Rust code as tokens. #name is replaced by the real name.', 30: '#( ... )* repeats once per field, like $( )* in macro_rules!.', 44: 'A normal unit test: parse_quote! builds the input, then we look at the output.'})}
{show('shop/src/main.rs', MAIN, {1: 'Macros are imported like any other item.', 3: 'One line asks the compiler to run our derive.', 16: 'The attribute macro rewrites this function.', 29: 'Checked and turned into a number at compile time, so it can be a const.'})}
{term(['$ cargo run -p shop'] + RUN, 'Real output')}
{note('The timing line changes on every run, because it measures real time on the build machine.', 'tip')}
''', kw=['derive macro', 'proc_macro_derive', 'DeriveInput', 'Data::Struct', 'Fields::Named', 'quote!', '#( )*', 'stringify!'])

K.lesson('errors', 'Good error messages', f'''
{talk('A macro that panics gives the user a confusing message pointing at the derive line. A good macro returns a compile error instead, attached to the exact piece of code that is wrong. syn Error new spanned does this: it takes the tokens the user wrote and a message, and to compile error turns it into a compile error the compiler shows with the usual arrows. Below, the app tries Describe on an enum and gives pin a code that starts with zero. Both errors point at the right spot, just like errors from rustc itself.')}
{show('shop/src/main.rs (wrong on purpose)', BAD, {3: 'Describe only supports structs.', 10: 'A PIN code cannot start with 0.'})}
{term(['$ cargo build -p shop'] + BADOUT, 'Real compiler output')}
{compiler('Each error has the message our macro wrote, and the arrow sits under <code>Size</code> and under the string. That is the span we passed to <code>new_spanned</code> and <code>lit.span()</code>. Never use <code>panic!</code> or <code>unwrap</code> on user input inside a macro.')}
''', kw=['syn::Error', 'new_spanned', 'to_compile_error', 'span', 'compile error', 'error messages'])

K.lesson('attrfn', 'Attribute and function like macros', f'''
{talk('An attribute macro is placed on an item, like a sticker on a parcel, and gets to replace the whole item. Our timed attribute wraps a function body with a stopwatch. Web frameworks use the same idea for route attributes, and tokio main turns an async main into a normal main that starts the runtime. A function like macro looks like a call with an exclamation mark, but it receives raw tokens, so it can check its input while compiling. Our pin macro accepts only a valid six digit Indian PIN code and turns it into a number, so a typo is caught before the program ever runs.')}
{show('shop-macros/src/lib.rs (#[timed])', PART_A, {2: 'An attribute macro gets the attribute arguments and the item it is on.', 4: 'Parse the function: visibility, signature and body.', 12: 'The original body runs inside a closure, so a return inside it still works.', 13: 'The timing goes to standard error.'})}
{show('shop-macros/src/lib.rs (pin!)', PART_F, {2: 'A function like macro, called as pin!(...).', 4: 'The input must be one string literal.', 6: 'The check runs while compiling, so a bad PIN never reaches a running program.', 8: 'The error points at the string the user wrote.', 13: 'The macro is replaced by a plain number.'})}
{versus('macro_rules! or a procedural macro', ['', 'macro_rules!', 'Procedural macro'], [
    ['Where it lives', 'Anywhere in your crate', 'Its own proc-macro crate'],
    ['Input', 'Matched against patterns', 'Any tokens, read with syn'],
    ['Can check values like a PIN', 'Only their shape', 'Yes, with real Rust code'],
    ['Build time cost', 'Small', 'Compiles syn and runs code in the compiler'],
    ['Use it for', 'Small repeated shapes of code', 'derive, attributes, checked literals, DSLs'],
], 'Start with a function, then macro_rules!, and use a procedural macro only when you need its power.')}
''', kw=['attribute macro', 'proc_macro_attribute', 'ItemFn', 'function like macro', 'LitStr', 'tokio::main', 'compile time checks'])

K.lesson('testing', 'Testing and debugging macros', f'''
{talk('Macros are code, so they need tests. The trick is to keep the real work in a function that uses proc macro two types instead of the compiler only proc macro types. Then a normal unit test can build an input with parse quote and look at the output. For errors that should stop compilation, the trybuild crate compiles small example files and checks that they fail with the expected message. And when you just want to see what a macro produced, cargo expand prints your code with every macro expanded.')}
{term(['$ cargo test -p shop-macros'] + TESTS, 'Real test output')}
{steps('A checklist for macro authors', ['Keep the logic in a function over proc_macro2::TokenStream and unit test it.', 'Return syn::Error with a good span instead of panicking.', 'Add trybuild tests for inputs that must fail to compile.', 'Look at the result with cargo expand (cargo install cargo-expand).', 'Enable only the syn features you need, because syn is a big part of build time.', 'Use full paths such as ::std::string::String in generated code, so user names cannot clash.'])}
{ladder(
    '<p>A procedural macro is a function in its own crate that turns tokens into tokens.</p>',
    '<p>Write a derive with syn and quote. Use #name holes and #( )* repetition.</p>',
    '<p>Return errors with spans. Write attribute and function like macros. Unit test with proc_macro2.</p>',
    '<p>Helper attributes like #[serde(rename)], generics in derives with split_for_impl, trybuild suites, and keeping build times low.</p>')}
''', kw=['testing macros', 'parse_quote!', 'proc_macro2', 'trybuild', 'cargo expand', 'build time', 'hygiene'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'Procedural macros are Rust functions that run <b>inside the compiler</b>, in a crate with <code>proc-macro = true</code>.',
    '<b>syn</b> reads tokens into a tree, <b>quote</b> writes code back with #holes and #( )* repetition.',
    '<b>Derive</b> adds items, <b>attribute</b> replaces an item, <b>function like</b> replaces a call.',
    'Return <b>syn::Error</b> with a span for clear compile errors. Never panic on user input.',
    'Test the logic with <b>proc_macro2</b> and parse_quote!, failures with trybuild, and look with cargo expand.'],
    'Real world Rust 4.1: command line tools.')}
{files('Three tasks a macro author meets: checking a PIN code, writing a describe line from field names, and turning CamelCase into snake_case.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why must a procedural macro live in its own crate?', ['Style rule', 'The compiler must build and run it before compiling the code that uses it', 'It is faster', 'To publish it'], 1, 'It runs in the compiler.', 'The crate has proc-macro = true.')
K.quiz('e', 'Which crate reads tokens into a syntax tree?', ['quote', 'syn', 'serde', 'tokio'], 1, 'syn.', 'quote writes code back.')
K.quiz('e', 'Which kind of macro is #[derive(Describe)]?', ['Attribute', 'Derive', 'Function like', 'Declarative'], 1, 'derive.', 'It adds items after the struct.')
K.quiz('m', 'In quote!, what does #name do?', ['Comments the line', 'Inserts the value of the variable name into the code', 'Makes a hash', 'Starts an attribute'], 1, 'A hole.', 'It works with any ToTokens value.')
K.quiz('m', 'What does <code>#( s.push(#items); )*</code> write?', ['One line', 'One line for each item', 'Nothing', 'An error'], 1, 'Repetition.', 'Like $( )* in macro_rules!.')
K.quiz('m', 'An attribute macro on a function gets what?', ['Nothing', 'The attribute arguments and the whole function', 'Only the name', 'Only the body'], 1, 'Two token streams.', 'It returns the replacement.')
K.quiz('m', 'How should a macro report bad input?', ['panic!', 'syn::Error with a span, turned into a compile error', 'println!', 'Ignore it'], 1, 'Compile error.', 'The arrow points at the right code.')
K.quiz('h', 'Why put macro logic in a function over proc_macro2::TokenStream?', ['Speed', 'So normal unit tests can call it outside the compiler', 'It is required', 'For docs'], 1, 'Testable.', 'proc_macro types only exist inside the compiler.')
K.quiz('h', 'Which crate checks that some inputs fail to compile with a given message?', ['trybuild', 'criterion', 'clap', 'anyhow'], 0, 'Compile-fail tests.', 'It compiles small files and compares errors.')
K.quiz('h', 'Why write ::std::string::String in generated code?', ['Shorter', 'So a user type named String cannot change what the macro means', 'Required by quote', 'Faster'], 1, 'Absolute paths.', 'Procedural macros are not fully hygienic.')
K.quiz('x', 'Interview: builds got slow after adding many derive macros. What helps?', ['Nothing', 'Fewer syn features, sharing one macro crate, and caching builds', 'Removing tests', 'Using unsafe'], 1, 'syn cost.', 'Procedural macros run on every build of the crate.')

K.calc('e', 'Order has 3 fields. How many push_str lines does the #( )* repetition write?', '3', 'One per field.', ['The fields are id, item and paid.', 'One line each.', eq('3')], check=3)
K.calc('e', 'A PIN code has how many digits?', '6', 'Indian postal code.', ['The pin! macro checks the length.', 'It must be exactly 6.', eq('6')], check=6)
K.calc('m', 'total(&[120, 45, 80]) returns what?', '245', 'Add.', ['120 + 45 = 165.', '165 + 80 = 245.', eq('245')], check=245)
K.calc('m', 'Describe on Point writes " x=3" and " y=-1" after "Point {". How many characters does " y=-1" have?', '5', 'Count each one.', ['A space, y, =, - and 1.', 'That is 5 characters.', eq('5')], check=5)
K.calc('h', 'A crate has 40 structs and each derive adds 12 lines. How many generated lines does the compiler see?', '480', 'Multiply.', ['Each struct gets its own impl.', '40 structs times 12 lines.', eq('40 &times; 12 = 480')], check=480)
K.calc('h', 'How many 6 digit PIN codes do not start with 0?', '900000', 'First digit 1 to 9.', ['The first digit has 9 choices.', 'Each of the other 5 digits has 10.', eq('9 &times; 10<sup>5</sup> = 900000')], check=900000)

K.assign('pinok', 'e', 'Check a PIN code',
         '<p>Write <code>valid_pin</code>: true only for exactly 6 ASCII digits that do not start with 0. This is the check the pin! macro runs while compiling.</p>',
         '''
fn valid_pin(s: &str) -> bool {
    false // replace this
}
''', [('valid_pin("110001")', 'true'), ('valid_pin("01234")', 'false'), ('valid_pin("56004a")', 'false'), ('valid_pin("5600011")', 'false')],
         '''
fn valid_pin(s: &str) -> bool {
    s.len() == 6 && s.bytes().all(|b| b.is_ascii_digit()) && !s.starts_with('0')
}
''', 'Check the length, that every byte is a digit, and the first character.', '<p>Moving checks like this into a macro turns a run time crash into a compile error.</p>')
K.assign('describe', 'm', 'The line a derive writes',
         '<p>Write <code>describe(name, fields)</code> that builds the same text as our derive: the name, <code>" {"</code>, then <code>" field=value"</code> for each pair, then <code>" }"</code>.</p>',
         '''
fn describe(name: &str, fields: &[(&str, &str)]) -> String {
    String::new() // replace this
}
''', [('describe("Point", &[("x", "3"), ("y", "-1")])', '"Point { x=3 y=-1 }"'), ('describe("Empty", &[])', '"Empty { }"')],
         '''
fn describe(name: &str, fields: &[(&str, &str)]) -> String {
    let mut s = format!("{name} {{");
    for (f, v) in fields {
        s.push_str(&format!(" {f}={v}"));
    }
    s.push_str(" }");
    s
}
''', 'Start with format!("{name} {{"), loop over the pairs, then add " }".', '<p>Writing the expected output by hand first makes the quote! template much easier to get right.</p>')
K.assign('snake', 'h', 'CamelCase to snake_case',
         '<p>Derive macros often turn a type name into a function or table name. Write <code>snake</code>: put an underscore before every capital letter except the first, and make everything lower case.</p>',
         '''
fn snake(name: &str) -> String {
    String::new() // replace this
}
''', [('snake("OrderItem")', '"order_item"'), ('snake("Point")', '"point"'), ('snake("HttpRequestLog")', '"http_request_log"')],
         '''
fn snake(name: &str) -> String {
    let mut out = String::new();
    for (i, c) in name.chars().enumerate() {
        if c.is_uppercase() && i > 0 {
            out.push('_');
        }
        out.extend(c.to_lowercase());
    }
    out
}
''', 'Loop with enumerate, push _ before an uppercase letter that is not first, then push the lowercase letter.', '<p>Crates such as heck do this with more rules, for example for names like HTTPServer.</p>')

K.must('Crate', '[lib] proc-macro = true, with syn (features full) and quote. The app depends on it.')
K.must('Derive', '#[proc_macro_derive(Name)] fn(input: TokenStream) -> TokenStream, parse_macro_input!(input as DeriveInput).')
K.must('quote!', '#var inserts a value, #( ... )* repeats. Return .into() a TokenStream.')
K.must('Errors', 'syn::Error::new_spanned(tokens, "msg").to_compile_error(). Never panic on user input.')
K.must('Other kinds', '#[proc_macro_attribute] (attr, item) replaces an item. #[proc_macro] replaces a call. Test with proc_macro2, trybuild, cargo expand.')

T = K.topic(
    slug='rs-proc-macros', topic='rs-proc-macros', step=(3, 'Unsafe and macros', 'rs-s3', 'The escape hatch below safe Rust and code that writes code.', 'Advanced'),
    title='Procedural macros in depth', short='Procedural macros', badge='3.7', minutes=55,
    lead='Build a real procedural macro crate: a derive macro with syn and quote, clear compile errors with spans, an attribute macro that times a function, a function like macro that checks a PIN code while compiling, and unit tests for macros.',
    desc='Rust procedural macros, proc-macro crate, TokenStream, syn DeriveInput, quote! interpolation and repetition, derive macro, attribute macro, function like macro, syn::Error new_spanned, to_compile_error, proc_macro2 unit tests, parse_quote!, trybuild, cargo expand',
    summary='A derive, an attribute and a function like macro built with syn and quote, with good errors and tests.',
    keywords=['procedural macro', 'derive', 'syn', 'quote', 'TokenStream'],
    recap='<p>Procedural macros are functions that run in the compiler: syn reads your code, quote writes new code, and syn::Error gives clear messages.</p>',
    added='2026-12-15')
