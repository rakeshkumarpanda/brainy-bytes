//== starter
type LimitCard struct {
	// your fields here
}

func NewLimitCard(cents, limit int) *LimitCard {
	// your code here
	return &LimitCard{}
}

func (c *LimitCard) TopUp(amount int) bool { return false }

func (c *LimitCard) Pay(amount int) bool { return false }

func (c *LimitCard) NewDay() {}

func (c *LimitCard) Balance() int { return -1 }

// Step is one call. A call without an amount has the amount 0.
type Step struct {
	Name   string
	Amount int
}

func play(card *LimitCard, steps []Step) []any {
	var answers []any
	for _, step := range steps {
		switch step.Name {
		case "TopUp":
			answers = append(answers, card.TopUp(step.Amount))
		case "Pay":
			answers = append(answers, card.Pay(step.Amount))
		case "Balance":
			answers = append(answers, card.Balance())
		case "NewDay":
			card.NewDay()
			answers = append(answers, nil)
		}
	}
	return answers
}
//== solution
type LimitCard struct {
	cents, limit, today int
}

func NewLimitCard(cents, limit int) *LimitCard {
	return &LimitCard{cents: cents, limit: limit}
}

func (c *LimitCard) TopUp(amount int) bool {
	if amount <= 0 {
		return false
	}
	c.cents += amount
	return true
}

func (c *LimitCard) Pay(amount int) bool {
	if amount <= 0 || amount > c.cents || c.today+amount > c.limit {
		return false
	}
	c.cents -= amount
	c.today += amount
	return true
}

func (c *LimitCard) NewDay() { c.today = 0 }

func (c *LimitCard) Balance() int { return c.cents }

// Step is one call. A call without an amount has the amount 0.
type Step struct {
	Name   string
	Amount int
}

func play(card *LimitCard, steps []Step) []any {
	var answers []any
	for _, step := range steps {
		switch step.Name {
		case "TopUp":
			answers = append(answers, card.TopUp(step.Amount))
		case "Pay":
			answers = append(answers, card.Pay(step.Amount))
		case "Balance":
			answers = append(answers, card.Balance())
		case "NewDay":
			card.NewDay()
			answers = append(answers, nil)
		}
	}
	return answers
}
//== tests
play(NewLimitCard(2000, 800), []Step{{"Pay", 650}, {"Pay", 250}, {"Pay", 150}, {"Balance", 0}})
play(NewLimitCard(2000, 800), []Step{{"Pay", 800}, {"Pay", 1}, {"NewDay", 0}, {"Pay", 800}, {"Balance", 0}})
play(NewLimitCard(100, 800), []Step{{"Pay", 200}, {"Pay", -5}, {"TopUp", -5}, {"TopUp", 200}, {"Pay", 300}, {"Balance", 0}})
