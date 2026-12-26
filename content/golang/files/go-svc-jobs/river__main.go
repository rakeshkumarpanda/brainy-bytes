package main

import (
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/riverqueue/river"
	"github.com/riverqueue/river/riverdriver/riverpgxv5"
	"github.com/riverqueue/river/rivermigrate"
)

// ReceiptArgs is what the job must know. It is stored as JSON.
type ReceiptArgs struct {
	TransferID int64 `json:"transfer_id"`
}

func (ReceiptArgs) Kind() string { return "receipt" }

type ReceiptWorker struct {
	river.WorkerDefaults[ReceiptArgs]
}

func (w *ReceiptWorker) Work(ctx context.Context, job *river.Job[ReceiptArgs]) error {
	fmt.Println("  worker: receipt for transfer", job.Args.TransferID)
	return nil
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()

	// River brings its own tables
	m, err := rivermigrate.New(riverpgxv5.New(pool), nil)
	if err != nil {
		log.Fatal(err)
	}
	res, err := m.Migrate(ctx, rivermigrate.DirectionUp, nil)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("river migrations applied:", len(res.Versions))
	pool.Exec(ctx, "CREATE TABLE transfers (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, amount bigint NOT NULL)")

	workers := river.NewWorkers()
	river.AddWorker(workers, &ReceiptWorker{})
	client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
		Queues:  map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 1}},
		Workers: workers,
	})
	if err != nil {
		log.Fatal(err)
	}

	// the transfer and its job, in one transaction
	pay := func(amount int64) error {
		return pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
			var id int64
			if err := tx.QueryRow(ctx, "INSERT INTO transfers (amount) VALUES ($1) RETURNING id", amount).Scan(&id); err != nil {
				return err
			}
			if _, err := client.InsertTx(ctx, tx, ReceiptArgs{TransferID: id}, nil); err != nil {
				return err
			}
			if amount > 100 {
				return fmt.Errorf("%d is over the limit", amount)
			}
			return nil
		})
	}
	show := func(when string) {
		rows, _ := pool.Query(ctx, "SELECT id || ' ' || kind || ' ' || args::text || ' ' || state FROM river_job ORDER BY id")
		list, _ := pgx.CollectRows(rows, pgx.RowTo[string])
		fmt.Println(when)
		for _, s := range list {
			fmt.Println("  job", s)
		}
	}
	fmt.Println("pay 30: ", pay(30))
	fmt.Println("pay 500:", pay(500))
	fmt.Println("pay 40: ", pay(40))
	show("before any worker runs:")

	done, cancel := client.Subscribe(river.EventKindJobCompleted)
	defer cancel()
	if err := client.Start(ctx); err != nil {
		log.Fatal(err)
	}
	<-done
	<-done
	if err := client.Stop(ctx); err != nil {
		log.Fatal(err)
	}
	show("after the workers ran:")
}
