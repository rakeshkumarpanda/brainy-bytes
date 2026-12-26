package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/riverqueue/river"
	"github.com/riverqueue/river/riverdriver/riverpgxv5"
	"github.com/riverqueue/river/rivermigrate"
)

type StatementArgs struct {
	Owner string `json:"owner"`
}

func (StatementArgs) Kind() string { return "statement" }

// InsertOpts are the settings of every statement job, wherever it is inserted.
func (StatementArgs) InsertOpts() river.InsertOpts {
	return river.InsertOpts{
		Queue:      "slow",
		UniqueOpts: river.UniqueOpts{ByArgs: true, ByPeriod: 24 * time.Hour},
	}
}

type ReceiptArgs struct {
	TransferID int64 `json:"transfer_id"`
}

func (ReceiptArgs) Kind() string { return "receipt" }

type StatementWorker struct {
	river.WorkerDefaults[StatementArgs]
}

func (*StatementWorker) Work(ctx context.Context, job *river.Job[StatementArgs]) error {
	time.Sleep(300 * time.Millisecond) // a statement is slow work
	return nil
}

type ReceiptWorker struct {
	river.WorkerDefaults[ReceiptArgs]
}

func (*ReceiptWorker) Work(ctx context.Context, job *river.Job[ReceiptArgs]) error { return nil }

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	m, err := rivermigrate.New(riverpgxv5.New(pool), nil)
	if err != nil {
		log.Fatal(err)
	}
	if _, err := m.Migrate(ctx, rivermigrate.DirectionUp, nil); err != nil {
		log.Fatal(err)
	}
	workers := river.NewWorkers()
	river.AddWorker(workers, &StatementWorker{})
	river.AddWorker(workers, &ReceiptWorker{})
	client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
		Queues: map[string]river.QueueConfig{
			river.QueueDefault: {MaxWorkers: 5}, // quick mails
			"slow":             {MaxWorkers: 1}, // statements never take more than one worker
		},
		Workers: workers,
	})
	if err != nil {
		log.Fatal(err)
	}
	for _, owner := range []string{"asha", "asha", "ravi", "mina"} {
		res, err := client.Insert(ctx, StatementArgs{Owner: owner}, nil)
		if err != nil {
			log.Fatal(err)
		}
		fmt.Printf("statement for %s: skipped as a duplicate: %t\n", owner, res.UniqueSkippedAsDuplicate)
	}
	client.Insert(ctx, ReceiptArgs{TransferID: 1}, nil) // inserted last

	done, cancel := client.Subscribe(river.EventKindJobCompleted)
	defer cancel()
	if err := client.Start(ctx); err != nil {
		log.Fatal(err)
	}
	for range 4 {
		e := <-done
		fmt.Println("done:", e.Job.Kind, "from queue", e.Job.Queue)
	}
	client.Stop(ctx)
}
