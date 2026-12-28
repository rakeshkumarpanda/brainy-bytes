//@note Rust cannot read the parameters of a function while the program runs. So each part has a method build that asks the container for what it needs, and the container writes down who asked for what. The finished parts lie in a map under their type, behind an Rc, because several parts may share one.
// Dependency injection by hand and by a container of a few lines.
use std::any::{Any, TypeId, type_name};
use std::collections::HashMap;
use std::rc::Rc;

struct Config {
    db: &'static str,
}

struct Pool {
    name: String,
}

struct Clock;

trait Today {
    fn today(&self) -> &'static str;
}

impl Today for Clock {
    fn today(&self) -> &'static str {
        "Monday"
    }
}

struct Orders {
    pool: Rc<Pool>,
    clock: Rc<dyn Today>,
}

fn new_pool(config: &Config) -> Pool {
    Pool { name: format!("pool to {}", config.db) }
}

impl Orders {
    fn place(&self) -> String {
        format!("saved with {} on {}", self.pool.name, self.clock.today())
    }
}

trait Part: 'static {
    fn build(container: &mut Container) -> Self;
}

impl Part for Config {
    fn build(_: &mut Container) -> Self {
        Config { db: "db.internal" }
    }
}

impl Part for Pool {
    fn build(container: &mut Container) -> Self {
        new_pool(&container.get::<Config>())
    }
}

impl Part for Clock {
    fn build(_: &mut Container) -> Self {
        Clock
    }
}

impl Part for Orders {
    fn build(container: &mut Container) -> Self {
        Orders { pool: container.get(), clock: container.get::<Clock>() }
    }
}

// by a container: it builds what is needed first
#[derive(Default)]
struct Container {
    ready: HashMap<TypeId, Rc<dyn Any>>,
    asked: Vec<Vec<&'static str>>, // for each part that is being built: what it has asked for
}

impl Container {
    fn get<T: Part>(&mut self) -> Rc<T> {
        let name = type_name::<T>().rsplit("::").next().unwrap_or("");
        if let Some(needs) = self.asked.last_mut() {
            needs.push(name);
        }
        if let Some(part) = self.ready.get(&TypeId::of::<T>()).and_then(|part| part.clone().downcast().ok()) {
            return part;
        }
        self.asked.push(vec![]);
        let part = Rc::new(T::build(self));
        println!("built    : {name} from {:?}", self.asked.pop().unwrap_or_default());
        self.ready.insert(TypeId::of::<T>(), part.clone());
        part
    }
}

// in a test: the same type, handed a false clock
struct Sunday;

impl Today for Sunday {
    fn today(&self) -> &'static str {
        "Sunday"
    }
}

fn main() {
    // by hand: one place that builds everything
    let config = Config { db: "db.internal" };
    let by_hand = Orders { pool: new_pool(&config).into(), clock: Rc::new(Clock) };
    println!("by hand  : {}", by_hand.place());
    println!("container: {}", Container::default().get::<Orders>().place());
    let in_a_test = Orders { pool: new_pool(&config).into(), clock: Rc::new(Sunday) };
    println!("in a test: {}", in_a_test.place());
}
