//== starter
struct LimitCard {
    // your fields here
}

impl LimitCard {
    fn new(cents: i32, limit: i32) -> Self {
        // your code here
        LimitCard {}
    }

    fn top_up(&mut self, amount: i32) -> bool {
        false
    }

    fn pay(&mut self, amount: i32) -> bool {
        false
    }

    fn new_day(&mut self) {}

    fn balance(&self) -> i32 {
        -1
    }
}

enum Step {
    TopUp(i32),
    Pay(i32),
    NewDay,
    Balance,
}
use Step::*;

// The answers have different types, so each one is turned into a text.
fn play(mut card: LimitCard, steps: &[Step]) -> Vec<String> {
    let answer = |step: &Step| match step {
        TopUp(amount) => card.top_up(*amount).to_string(),
        Pay(amount) => card.pay(*amount).to_string(),
        Balance => card.balance().to_string(),
        NewDay => {
            card.new_day();
            "null".to_string()
        }
    };
    steps.iter().map(answer).collect()
}
//== solution
struct LimitCard {
    cents: i32,
    limit: i32,
    today: i32,
}

impl LimitCard {
    fn new(cents: i32, limit: i32) -> Self {
        LimitCard { cents, limit, today: 0 }
    }

    fn top_up(&mut self, amount: i32) -> bool {
        if amount <= 0 {
            return false;
        }
        self.cents += amount;
        true
    }

    fn pay(&mut self, amount: i32) -> bool {
        if amount <= 0 || amount > self.cents || self.today + amount > self.limit {
            return false;
        }
        self.cents -= amount;
        self.today += amount;
        true
    }

    fn new_day(&mut self) {
        self.today = 0;
    }

    fn balance(&self) -> i32 {
        self.cents
    }
}

enum Step {
    TopUp(i32),
    Pay(i32),
    NewDay,
    Balance,
}
use Step::*;

// The answers have different types, so each one is turned into a text.
fn play(mut card: LimitCard, steps: &[Step]) -> Vec<String> {
    let answer = |step: &Step| match step {
        TopUp(amount) => card.top_up(*amount).to_string(),
        Pay(amount) => card.pay(*amount).to_string(),
        Balance => card.balance().to_string(),
        NewDay => {
            card.new_day();
            "null".to_string()
        }
    };
    steps.iter().map(answer).collect()
}
//== tests
play(LimitCard::new(2000, 800), &[Pay(650), Pay(250), Pay(150), Balance])
play(LimitCard::new(2000, 800), &[Pay(800), Pay(1), NewDay, Pay(800), Balance])
play(LimitCard::new(100, 800), &[Pay(200), Pay(-5), TopUp(-5), TopUp(200), Pay(300), Balance])
