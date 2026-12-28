package main

import (
	"context"
	"os"
	"sync"
	"testing"

	"example.com/bank/db"
	"github.com/jackc/pgx/v5/pgxpool"
)

func TestTenRequestsWithOneKey(t *testing.T) {
	url := os.Getenv("DATABASE_URL")
	if url == "" {
		t.Skip("DATABASE_URL is not set")
	}
	ctx := t.Context()
	pool, err := pgxpool.New(ctx, url)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(pool.Close)
	if err := migrate(ctx, pool); err != nil {
		t.Fatal(err)
	}
	q := db.New(pool)
	jobs, err := newJobs(ctx, pool, &ReceiptWorker{q: q, send: logMail}) // not started, so the jobs stay in the table
	if err != nil {
		t.Fatal(err)
	}
	s := &Server{pool: pool, q: q, jobs: jobs}
	a, err := q.CreateAccount(ctx, db.CreateAccountParams{Owner: "asha", Balance: 100})
	if err != nil {
		t.Fatal(err)
	}
	b, err := q.CreateAccount(ctx, db.CreateAccountParams{Owner: "ravi", Balance: 0})
	if err != nil {
		t.Fatal(err)
	}

	var wg sync.WaitGroup
	var mu sync.Mutex
	first, repeats := 0, 0
	for range 10 {
		wg.Go(func() {
			_, replay, err := s.Transfer(ctx, "key-1", a.ID, b.ID, 30)
			mu.Lock()
			defer mu.Unlock()
			switch {
			case err != nil:
				t.Error(err)
			case replay:
				repeats++
			default:
				first++
			}
		})
	}
	wg.Wait()

	got, _ := q.GetAccount(ctx, a.ID)
	n := count(ctx, pool)
	t.Logf("really moved: %d, repeated answers: %d, asha has %d, jobs in the table: %d", first, repeats, got.Balance, n)
	if first != 1 || repeats != 9 || got.Balance != 70 || n != 1 {
		t.Fatal("want 1 transfer, 9 repeats, 70 left and 1 job")
	}
}

func count(ctx context.Context, pool *pgxpool.Pool) (n int) {
	pool.QueryRow(ctx, "SELECT count(*) FROM river_job").Scan(&n)
	return n
}
