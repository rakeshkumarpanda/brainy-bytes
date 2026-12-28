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

type MailArgs struct {
	To string `json:"to"`
}

func (MailArgs) Kind() string { return "mail" }

type MailWorker struct {
	river.WorkerDefaults[MailArgs]
}

// NextRetry replaces the long default pauses, so that this page does not have to wait for minutes.
func (w *MailWorker) NextRetry(job *river.Job[MailArgs]) time.Time {
	return time.Now().Add(time.Duration(job.Attempt) * 200 * time.Millisecond)
}

func (w *MailWorker) Timeout(job *river.Job[MailArgs]) time.Duration { return 300 * time.Millisecond }

func (w *MailWorker) Work(ctx context.Context, job *river.Job[MailArgs]) error {
	switch {
	case job.Args.To == "asha" && job.Attempt < 3:
		return errors.New("mail service: 503 busy") // a passing trouble
	case job.Args.To == "nobody":
		return river.JobCancel(errors.New("this address does not exist")) // will never work
	case job.Args.To == "ravi":
		panic("nil map in the template") // a bug of ours
	case job.Args.To == "slow":
		select { // a call that hangs, but listens to the context
		case <-time.After(time.Hour):
		case <-ctx.Done():
			return ctx.Err()
		}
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

	workers := river.NewWorkers()
	river.AddWorker(workers, &MailWorker{})
	client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
		Queues:      map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 5}},
		Workers:     workers,
		MaxAttempts: 3,
		Logger:      quiet,
	})
	if err != nil {
		log.Fatal(err)
	}
	for _, to := range []string{"mina", "asha", "nobody", "ravi", "slow"} {
		if _, err := client.Insert(ctx, MailArgs{To: to}, nil); err != nil {
			log.Fatal(err)
		}
	}
	events, cancel := client.Subscribe(river.EventKindJobCompleted, river.EventKindJobCancelled, river.EventKindJobFailed)
	defer cancel()
	if err := client.Start(ctx); err != nil {
		log.Fatal(err)
	}
	for left := 5; left > 0; {
		if e := <-events; e.Job.FinalizedAt != nil { // no further try will follow
			left--
		}
	}
	client.Stop(ctx)

	rows, err := pool.Query(ctx, `SELECT args->>'to', state::text, attempt, coalesce(errors[array_length(errors, 1)]->>'error', '')
        FROM river_job ORDER BY id`)
	if err != nil {
		log.Fatal(err)
	}
	defer rows.Close()
	for rows.Next() {
		var to, state, last string
		var tries int
		rows.Scan(&to, &state, &tries, &last)
		fmt.Printf("%-7s %-10s tries: %d  %s\n", to, state, tries, last)
	}
}
