//@note The fields of a struct are private for its module, so the card has a module of its own here. A write to cents from outside does not compile, and the second attempt to cheat stands in the program only as a comment. A wrong amount comes back as an Err, because Rust has no exceptions.
//@varies The refused loading prints the text of the error, and there is only one of them, because the compiler refuses the second attempt before the program runs.
// The same card as an object. The number and the rules for it live in one place.
mod lunch {
    pub struct LunchCard {
        pub owner: String,
        cents: i32, // without pub: only this module can reach it
    }

    impl LunchCard {
        pub fn new(owner: &str, cents: i32) -> Result<Self, &'static str> {
            let mut card = LunchCard { owner: owner.to_string(), cents: 0 };
            if cents != 0 {
                card.top_up(cents)?;
            }
            Ok(card)
        }

        pub fn cents(&self) -> i32 {
            self.cents
        }

        pub fn top_up(&mut self, cents: i32) -> Result<(), &'static str> {
            if cents <= 0 {
                return Err("load an amount above zero");
            }
            self.cents += cents;
            Ok(())
        }

        /// Says whether the card had enough. A wrong amount is an error.
        pub fn pay(&mut self, cents: i32) -> Result<bool, &'static str> {
            if cents <= 0 {
                return Err("pay an amount above zero");
            }
            if cents > self.cents {
                return Ok(false);
            }
            self.cents -= cents;
            Ok(true)
        }
    }
}

use lunch::LunchCard;

fn main() -> Result<(), &'static str> {
    let (mut mira, tom) = (LunchCard::new("Mira", 1200)?, LunchCard::new("Tom", 500)?);
    println!("first lunch:  {} {}", mira.pay(650)?, mira.cents());
    println!("second lunch: {} {}", mira.pay(650)?, mira.cents());
    println!("{} still has {}", tom.owner, tom.cents());
    if let Err(e) = mira.top_up(-900) {
        println!("refused:      {e}");
    }
    // mira.cents = 9999;      the compiler says: field `cents` of struct `LunchCard` is private
    println!("at the end:   {}", mira.cents());
    Ok(())
}
