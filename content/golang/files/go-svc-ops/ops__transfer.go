package main

import (
	"context"
	"errors"

	"example.com/bank/db"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/riverqueue/river"
)

var errKeyReused = errors.New("this key was used for another transfer")

type Server struct {
	pool *pgxpool.Pool
	q    *db.Queries
	jobs *river.Client[pgx.Tx]
}

// Transfer moves money once for each key. The bool says that the transfer had already happened before.
func (s *Server) Transfer(ctx context.Context, key string, from, to, amount int64) (db.Transfer, bool, error) {
	var t db.Transfer
	replay := false
	err := pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		q := s.q.WithTx(tx)

		// 1. claim the key. A second request with the same key waits here until the first one has ended.
		var err error
		t, err = q.ClaimTransfer(ctx, db.ClaimTransferParams{FromID: from, ToID: to, Amount: amount, IdemKey: key})
		if errors.Is(err, pgx.ErrNoRows) {
			replay = true
			if t, err = q.GetTransferByKey(ctx, key); err != nil {
				return err
			}
			if t.FromID != from || t.ToID != to || t.Amount != amount {
				return errKeyReused
			}
			return nil
		}
		if err != nil {
			return err
		}

		// 2. move the money, lower id first, as in the chapter about the data layer
		first, second := db.AddBalanceParams{ID: from, Amount: -amount}, db.AddBalanceParams{ID: to, Amount: amount}
		if to < from {
			first, second = second, first
		}
		if _, err := q.AddBalance(ctx, first); err != nil {
			return err
		}
		if _, err := q.AddBalance(ctx, second); err != nil {
			return err
		}

		// 3. write down the job. It counts only if the money moved.
		_, err = s.jobs.InsertTx(ctx, tx, ReceiptArgs{TransferID: t.ID, Trace: traceOf(ctx)}, nil)
		return err
	})
	return t, replay, err
}
