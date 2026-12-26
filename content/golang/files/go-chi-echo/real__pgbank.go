package main

import (
	"context"
	"errors"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

// pgBank gives the bank of the last chapters the shape that the web layer asks for.
type pgBank struct{ s *Server }

func (b pgBank) Account(ctx context.Context, id int64) (Account, error) {
	a, err := b.s.q.GetAccount(ctx, id)
	return Account{ID: a.ID, Owner: a.Owner, Balance: a.Balance}, plain(err)
}

func (b pgBank) Transfer(ctx context.Context, key string, t Transfer) (Transfer, bool, error) {
	d, replay, err := b.s.Transfer(ctx, key, t.From, t.To, t.Amount)
	return Transfer{ID: d.ID, From: d.FromID, To: d.ToID, Amount: d.Amount}, replay, plain(err)
}

// plain turns the errors of the database into the errors of the bank.
func plain(err error) error {
	var pg *pgconn.PgError
	switch {
	case errors.Is(err, pgx.ErrNoRows):
		return ErrNotFound
	case errors.Is(err, errKeyReused):
		return ErrKeyReused
	case errors.As(err, &pg) && pg.Code == "23503": // a foreign key without its row
		return ErrNotFound
	case errors.As(err, &pg) && pg.Code == "23514": // CHECK (balance >= 0)
		return ErrFunds
	}
	return err
}
