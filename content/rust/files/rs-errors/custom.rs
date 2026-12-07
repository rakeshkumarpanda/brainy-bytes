// 1.6 Error handling: panic and Result
// Example "custom" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

use std::fmt;

#[derive(Debug)]
enum BankError {
    NotEnoughMoney { needed: u32, have: u32 },
    AccountLocked,
}

impl fmt::Display for BankError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match self {
            BankError::NotEnoughMoney { needed, have } => write!(f, "need {needed} but only have {have}"),
            BankError::AccountLocked => write!(f, "the account is locked"),
        }
    }
}

impl std::error::Error for BankError {}

struct Account {
    balance: u32,
    locked: bool,
}

impl Account {
    fn withdraw(&mut self, amount: u32) -> Result<u32, BankError> {
        if self.locked {
            return Err(BankError::AccountLocked);
        }
        if amount > self.balance {
            return Err(BankError::NotEnoughMoney { needed: amount, have: self.balance });
        }
        self.balance -= amount;
        Ok(self.balance)
    }
}

fn main() {
    let mut acc = Account { balance: 100, locked: false };
    println!("{:?}", acc.withdraw(30));
    match acc.withdraw(500) {
        Ok(left) => println!("left {left}"),
        Err(e) => println!("refused: {e}"),
    }
    acc.locked = true;
    if let Err(e) = acc.withdraw(1) {
        println!("refused: {e} ({e:?})");
    }
}
