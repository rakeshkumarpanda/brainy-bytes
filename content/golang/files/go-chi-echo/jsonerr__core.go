package main

import (
	"context"
	"errors"
	"net/http"
	"sync"
)

type Account struct {
	ID      int64  `json:"id"`
	Owner   string `json:"owner"`
	Balance int64  `json:"balance"`
}

type Transfer struct {
	ID     int64 `json:"id"`
	From   int64 `json:"from"`
	To     int64 `json:"to"`
	Amount int64 `json:"amount"`
}

var (
	ErrNotFound  = errors.New("account not found")
	ErrFunds     = errors.New("insufficient funds")
	ErrKeyReused = errors.New("this key was used for another transfer")
)

// Bank is everything that the web layer may ask for. It knows nothing about HTTP.
type Bank interface {
	Account(ctx context.Context, id int64) (Account, error)
	Transfer(ctx context.Context, key string, t Transfer) (done Transfer, replay bool, err error)
}

// problem checks a transfer before the bank sees it.
func (t Transfer) problem() string {
	if t.From <= 0 || t.To <= 0 || t.Amount <= 0 || t.From == t.To {
		return "from, to and a positive amount are required"
	}
	return ""
}

// statusOf is the only place that knows which error means which status.
func statusOf(err error) (int, string) {
	switch {
	case errors.Is(err, ErrNotFound):
		return http.StatusNotFound, err.Error()
	case errors.Is(err, ErrFunds), errors.Is(err, ErrKeyReused):
		return http.StatusUnprocessableEntity, err.Error()
	}
	return http.StatusInternalServerError, "internal error"
}

// memBank keeps the money in memory, for tests and for this page.
type memBank struct {
	mu    sync.Mutex
	money map[int64]*Account
	done  map[string]Transfer
}

func newMemBank() *memBank {
	return &memBank{done: map[string]Transfer{}, money: map[int64]*Account{1: {1, "asha", 100}, 2: {2, "ravi", 50}}}
}

func (b *memBank) Account(_ context.Context, id int64) (Account, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if a, ok := b.money[id]; ok {
		return *a, nil
	}
	return Account{}, ErrNotFound
}

func (b *memBank) Transfer(_ context.Context, key string, t Transfer) (Transfer, bool, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if old, ok := b.done[key]; ok {
		t.ID = old.ID
		if t != old {
			return Transfer{}, false, ErrKeyReused
		}
		return old, true, nil
	}
	from, to := b.money[t.From], b.money[t.To]
	if from == nil || to == nil {
		return Transfer{}, false, ErrNotFound
	}
	if from.Balance < t.Amount {
		return Transfer{}, false, ErrFunds
	}
	from.Balance -= t.Amount
	to.Balance += t.Amount
	t.ID = int64(len(b.done) + 1)
	b.done[key] = t
	return t, false, nil
}
