//== starter
import "errors"

var (
	ErrReused  = errors.New("key reused")
	ErrRefused = errors.New("refused")
)

type Bank struct {
	balance, keep int
}

func NewBank(balance, keep int) *Bank {
	return &Bank{balance: balance, keep: keep}
}

// Pay returns the new balance, or one of the two errors.
func (b *Bank) Pay(key string, amount, now int) (int, error) {
	// your code here
	return b.balance, nil
}

type Call struct {
	Key         string
	Amount, Now int
}

func play(balance, keep int, calls ...Call) []any {
	bank, answers := NewBank(balance, keep), []any{}
	for _, c := range calls {
		left, err := bank.Pay(c.Key, c.Amount, c.Now)
		if err != nil {
			answers = append(answers, err.Error())
		} else {
			answers = append(answers, left)
		}
	}
	return answers
}
//== solution
import "errors"

var (
	ErrReused  = errors.New("key reused")
	ErrRefused = errors.New("refused")
)

type done struct {
	at, amount, answer int
}

type Bank struct {
	balance, keep int
	done          map[string]done
}

func NewBank(balance, keep int) *Bank {
	return &Bank{balance: balance, keep: keep, done: map[string]done{}}
}

// Pay returns the new balance, or one of the two errors.
func (b *Bank) Pay(key string, amount, now int) (int, error) {
	if old, ok := b.done[key]; ok && now-old.at <= b.keep {
		if amount != old.amount {
			return 0, ErrReused
		}
		return old.answer, nil
	}
	if amount > b.balance {
		return 0, ErrRefused
	}
	b.balance -= amount
	b.done[key] = done{now, amount, b.balance}
	return b.balance, nil
}

type Call struct {
	Key         string
	Amount, Now int
}

func play(balance, keep int, calls ...Call) []any {
	bank, answers := NewBank(balance, keep), []any{}
	for _, c := range calls {
		left, err := bank.Pay(c.Key, c.Amount, c.Now)
		if err != nil {
			answers = append(answers, err.Error())
		} else {
			answers = append(answers, left)
		}
	}
	return answers
}
//== tests
play(1000, 60, Call{"a", 100, 0}, Call{"a", 100, 5}, Call{"b", 100, 6})
play(1000, 60, Call{"a", 100, 0}, Call{"b", 50, 1}, Call{"a", 100, 2})
play(1000, 60, Call{"a", 100, 0}, Call{"a", 200, 5})
play(50, 60, Call{"a", 100, 0}, Call{"a", 40, 1}, Call{"a", 40, 2})
play(1000, 60, Call{"a", 100, 0}, Call{"a", 100, 60}, Call{"a", 100, 61})
