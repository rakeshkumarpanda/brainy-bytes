package main

import (
	"context"
	"fmt"
	"log"
	"time"

	"example.com/bank/db"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/riverqueue/river"
	"github.com/riverqueue/river/riverdriver/riverpgxv5"
	"github.com/riverqueue/river/rivermigrate"
)

type ReceiptArgs struct {
	TransferID int64 `json:"transfer_id"`
}

func (ReceiptArgs) Kind() string { return "receipt" }

type ReceiptWorker struct {
	river.WorkerDefaults[ReceiptArgs]
	q    *db.Queries
	send func(ctx context.Context, key, text string) error // the mail service
}

func (w *ReceiptWorker) Work(ctx context.Context, job *river.Job[ReceiptArgs]) error {
	r, err := w.q.GetReceipt(ctx, job.Args.TransferID)
	if err != nil {
		return err
	}
	key := fmt.Sprintf("receipt-%d", r.ID) // the same in every try
	return w.send(ctx, key, fmt.Sprintf("%s sent %d to %s", r.FromOwner, r.Amount, r.ToOwner))
}

// newJobs makes the tables of River and a client with its workers.
func newJobs(ctx context.Context, pool *pgxpool.Pool, w *ReceiptWorker) (*river.Client[pgx.Tx], error) {
	driver := riverpgxv5.New(pool)
	m, err := rivermigrate.New(driver, nil)
	if err != nil {
		return nil, err
	}
	if _, err := m.Migrate(ctx, rivermigrate.DirectionUp, nil); err != nil {
		return nil, err
	}
	workers := river.NewWorkers()
	river.AddWorker(workers, w)
	return river.NewClient(driver, &river.Config{
		Queues:          map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 10}},
		Workers:         workers,
		JobTimeout:      10 * time.Second,
		SoftStopTimeout: 5 * time.Second,
	})
}

// logMail stands for a real mail service. A real one gets the key as well, and drops repeats.
func logMail(_ context.Context, key, text string) error {
	log.Printf("mail %s: %s", key, text)
	return nil
}
