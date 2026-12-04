// 2.1 Packages, crates and modules
// Example "fields" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

mod back_of_house {
    pub struct Breakfast {
        pub toast: String,
        seasonal_fruit: String,        // private field
    }

    impl Breakfast {
        pub fn summer(toast: &str) -> Breakfast {
            Breakfast {
                toast: String::from(toast),
                seasonal_fruit: String::from("peaches"),
            }
        }
        pub fn fruit(&self) -> &str {
            &self.seasonal_fruit
        }
    }

    #[derive(Debug)]
    pub enum Appetizer {
        Soup,                          // variants of a pub enum are all pub
        Salad,
    }
}

fn main() {
    let mut meal = back_of_house::Breakfast::summer("Rye");
    meal.toast = String::from("Wheat");          // allowed: toast is pub
    println!("I'd like {} toast please, with {}", meal.toast, meal.fruit());
    // meal.seasonal_fruit = String::from("blueberries");   // error E0616: field is private
    let order = (back_of_house::Appetizer::Soup, back_of_house::Appetizer::Salad);
    println!("{order:?}");
}
