package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/riverqueue/river"
	"github.com/riverqueue/river/riverdriver/riverpgxv5"
	"github.com/riverqueue/river/rivermigrate"
)

// mailService is somebody else's server. It remembers the keys that it has seen.
type mailService struct {
	delivered int
	seen      map[string]bool
}

func (m *mailService) send(key, text string) {
	if key != "" && m.seen[key] {
		return // the same letter again, so do nothing and say yes
	}
	m.seen[key] = true
	m.delivered++
}

type ReceiptArgs struct {
	TransferID int64 `json:"transfer_id"`
}

func (ReceiptArgs) Kind() string { return "receipt" }

type ReceiptWorker struct {
	river.WorkerDefaults[ReceiptArgs]
	mail   *mailService
	useKey bool
}

func (w *ReceiptWorker) NextRetry(*river.Job[ReceiptArgs]) time.Time { return time.Now() }

func (w *ReceiptWorker) Work(ctx context.Context, job *river.Job[ReceiptArgs]) error {
	key := ""
	if w.useKey {
		key = fmt.Sprintf("receipt-%d", job.Args.TransferID)
	}
	w.mail.send(key, "30 rupees moved")
	if job.Attempt == 1 {
		return errors.New("connection reset by peer") // the mail went out, only the answer got lost
	}
	return nil
}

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
	for _, useKey := range []bool{false, true} {
		mail := &mailService{seen: map[string]bool{}}
		workers := river.NewWorkers()
		river.AddWorker(workers, &ReceiptWorker{mail: mail, useKey: useKey})
		client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
			Queues:  map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 1}},
			Workers: workers,
			Logger:  quiet,
		})
		if err != nil {
			log.Fatal(err)
		}
		done, cancel := client.Subscribe(river.EventKindJobCompleted)
		client.Insert(ctx, ReceiptArgs{TransferID: 7}, nil)
		if err := client.Start(ctx); err != nil {
			log.Fatal(err)
		}
		e := <-done
		cancel()
		client.Stop(ctx)
		fmt.Printf("with a key: %-5v job tries: %d, mails delivered: %d\n", useKey, e.Job.Attempt, mail.delivered)
	}
}
