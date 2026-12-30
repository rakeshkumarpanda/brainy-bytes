// 4.1 The trouble with distributed systems
// Assignment: A bank that recognises repeated requests. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-dedupe.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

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

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("play(1000, 60, Call{\"a\", 100, 0}, Call{\"a\", 100, 5}, Call{\"b\", 100, 6})", "[900,900,800]", func() any {
		return play(1000, 60, Call{"a", 100, 0}, Call{"a", 100, 5}, Call{"b", 100, 6})
	})
	bbCheck("play(1000, 60, Call{\"a\", 100, 0}, Call{\"b\", 50, 1}, Call{\"a\", 100, 2})", "[900,850,900]", func() any {
		return play(1000, 60, Call{"a", 100, 0}, Call{"b", 50, 1}, Call{"a", 100, 2})
	})
	bbCheck("play(1000, 60, Call{\"a\", 100, 0}, Call{\"a\", 200, 5})", "[900,\"key reused\"]", func() any {
		return play(1000, 60, Call{"a", 100, 0}, Call{"a", 200, 5})
	})
	bbCheck("play(50, 60, Call{\"a\", 100, 0}, Call{\"a\", 40, 1}, Call{\"a\", 40, 2})", "[\"refused\",10,10]", func() any {
		return play(50, 60, Call{"a", 100, 0}, Call{"a", 40, 1}, Call{"a", 40, 2})
	})
	bbCheck("play(1000, 60, Call{\"a\", 100, 0}, Call{\"a\", 100, 60}, Call{\"a\", 100, 61})", "[900,900,800]", func() any {
		return play(1000, 60, Call{"a", 100, 0}, Call{"a", 100, 60}, Call{"a", 100, 61})
	})
}
