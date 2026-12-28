//== starter
use std::cell::{Cell, RefCell};

struct NoAnswer;
type Service<'a> = Box<dyn FnMut(&str) -> Result<String, NoAnswer> + 'a>;

// The log is a RefCell, so that a wrapper can write to it while trial still holds it.
fn wrap<'a>(service: Service<'a>, names: &[&str], log: &'a RefCell<Vec<String>>) -> Service<'a> {
    // your code here. Write to the log with log.borrow_mut().push(...)
    service
}

fn trial(names: &[&str], failures: u32, keys: &[&str]) -> (Vec<String>, Vec<String>, u32) {
    let (calls, log) = (Cell::new(0), RefCell::new(vec![]));
    let service = Box::new(|key: &str| {
        calls.set(calls.get() + 1);
        if calls.get() <= failures { Err(NoAnswer) } else { Ok(key.to_uppercase()) }
    });
    let mut f = wrap(service, names, &log);
    let answers = keys.iter().map(|key| f(key).unwrap_or("error".to_string())).collect();
    drop(f);
    (answers, log.take(), calls.get())
}
//== solution
use std::cell::{Cell, RefCell};
use std::collections::HashMap;

struct NoAnswer;
type Service<'a> = Box<dyn FnMut(&str) -> Result<String, NoAnswer> + 'a>;

// The log is a RefCell, so that a wrapper can write to it while trial still holds it.
fn wrap<'a>(service: Service<'a>, names: &[&str], log: &'a RefCell<Vec<String>>) -> Service<'a> {
    // begin with the innermost wrapper
    names.iter().rev().fold(service, |mut inner, name| match *name {
        "log" => Box::new(move |key| {
            log.borrow_mut().push(key.to_string());
            inner(key)
        }),
        "cache" => {
            let mut kept: HashMap<String, String> = HashMap::new();
            Box::new(move |key| {
                if !kept.contains_key(key) {
                    kept.insert(key.to_string(), inner(key)?); // an error leaves here and is never kept
                }
                Ok(kept[key].clone())
            })
        }
        _ => Box::new(move |key| inner(key).or_else(|_| inner(key)).or_else(|_| inner(key))),
    })
}

fn trial(names: &[&str], failures: u32, keys: &[&str]) -> (Vec<String>, Vec<String>, u32) {
    let (calls, log) = (Cell::new(0), RefCell::new(vec![]));
    let service = Box::new(|key: &str| {
        calls.set(calls.get() + 1);
        if calls.get() <= failures { Err(NoAnswer) } else { Ok(key.to_uppercase()) }
    });
    let mut f = wrap(service, names, &log);
    let answers = keys.iter().map(|key| f(key).unwrap_or("error".to_string())).collect();
    drop(f);
    (answers, log.take(), calls.get())
}
//== tests
trial(&["log", "cache", "retry"], 2, &["a", "a", "b"])
trial(&["cache", "retry", "log"], 2, &["a", "a", "b"])
trial(&["cache", "log"], 1, &["a", "a", "a"])
trial(&["retry"], 5, &["a", "a"])
