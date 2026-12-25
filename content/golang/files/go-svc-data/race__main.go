package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"sync"
	"time"

	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
)

// move takes money from one account to the other. ordered=true locks the lower id first.
func move(ctx context.Context, pool *pgxpool.Pool, from, to int, ordered bool) error {
	tx, err := pool.Begin(ctx)
	if err != nil {
		return err
	}
	defer tx.Rollback(ctx)
	a, b := from, to
	if ordered && b < a {
		a, b = b, a
	}
	delta := map[int]int{from: -1, to: 1}
	if _, err := tx.Exec(ctx, "UPDATE accounts SET balance = balance + $1 WHERE id = $2", delta[a], a); err != nil {
		return err
	}
	time.Sleep(20 * time.Millisecond) // the other transfer gets time to lock its first row
	if _, err := tx.Exec(ctx, "UPDATE accounts SET balance = balance + $1 WHERE id = $2", delta[b], b); err != nil {
		return err
	}
	return tx.Commit(ctx)
}

func run(ctx context.Context, pool *pgxpool.Pool, ordered bool) {
	pool.Exec(ctx, "UPDATE accounts SET balance = 1000")
	var wg sync.WaitGroup
	var mu sync.Mutex
	deadlocks, ok := 0, 0
	for i := 0; i < 10; i++ {
		for _, dir := range [][2]int{{1, 2}, {2, 1}} {
			wg.Add(1)
			go func() {
				defer wg.Done()
				err := move(ctx, pool, dir[0], dir[1], ordered)
				mu.Lock()
				defer mu.Unlock()
				var pg *pgconn.PgError
				switch {
				case err == nil:
					ok++
				case errors.As(err, &pg) && pg.Code == "40P01":
					deadlocks++
				default:
					log.Print(err)
				}
			}()
		}
	}
	wg.Wait()
	var total int
	pool.QueryRow(ctx, "SELECT sum(balance) FROM accounts").Scan(&total)
	fmt.Printf("ordered=%v: %d committed, %d stopped by deadlock_detected (40P01), total money %d\n", ordered, ok, deadlocks, total)
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	pool.Exec(ctx, "CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL CHECK (balance >= 0))")
	pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 1000), (2, 1000)")

	run(ctx, pool, false)
	run(ctx, pool, true)
}
