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

type ReportArgs struct {
	Name string        `json:"name"`
	Need time.Duration `json:"need"`
}

func (ReportArgs) Kind() string { return "report" }

type ReportWorker struct {
	river.WorkerDefaults[ReportArgs]
	begun chan string
}

func (w *ReportWorker) Work(ctx context.Context, job *river.Job[ReportArgs]) error {
	w.begun <- job.Args.Name
	select {
	case <-time.After(job.Args.Need):
		fmt.Println("  ", job.Args.Name, "finished")
		return nil
	case <-ctx.Done():
		fmt.Println("  ", job.Args.Name, "was told to stop")
		return errors.New("stopped before the end")
	}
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
	w := &ReportWorker{begun: make(chan string, 9)}
	workers := river.NewWorkers()
	river.AddWorker(workers, w)
	client, err := river.NewClient(riverpgxv5.New(pool), &river.Config{
		Queues:          map[string]river.QueueConfig{river.QueueDefault: {MaxWorkers: 2}},
		Workers:         workers,
		SoftStopTimeout: time.Second,
		Logger:          quiet,
	})
	if err != nil {
		log.Fatal(err)
	}
	for _, a := range []ReportArgs{{"short", 400 * time.Millisecond}, {"long", time.Minute}, {"waiting", 100 * time.Millisecond}} {
		client.Insert(ctx, a, nil)
	}
	if err := client.Start(ctx); err != nil {
		log.Fatal(err)
	}
	<-w.begun
	<-w.begun // two workers are busy, the third job waits in the table

	fmt.Println("the deploy begins, Stop is called")
	start := time.Now()
	err = client.Stop(ctx)
	fmt.Printf("Stop returned after about %.1f s, error: %v\n", time.Since(start).Seconds(), err)

	rows, err := pool.Query(ctx, "SELECT args->>'name', state::text FROM river_job ORDER BY id")
	if err != nil {
		log.Fatal(err)
	}
	defer rows.Close()
	for rows.Next() {
		var name, state string
		rows.Scan(&name, &state)
		fmt.Printf("%-8s %s\n", name, state)
	}
}
