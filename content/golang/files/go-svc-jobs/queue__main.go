package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// next takes one message, works on it for 50 ms and marks it. It reports false when nothing is left.
func next(ctx context.Context, pool *pgxpool.Pool, lock string, work func(id int64)) (bool, error) {
	var id int64
	err := pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
		err := tx.QueryRow(ctx, "SELECT id FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 1 "+lock).Scan(&id)
		if err != nil {
			return err
		}
		work(id)
		_, err = tx.Exec(ctx, "UPDATE outbox SET sent_at = now() WHERE id = $1", id)
		return err
	})
	if errors.Is(err, pgx.ErrNoRows) {
		return false, nil
	}
	return err == nil, err
}

func run(ctx context.Context, pool *pgxpool.Pool, name, lock string) {
	pool.Exec(ctx, "TRUNCATE outbox RESTART IDENTITY")
	pool.Exec(ctx, "INSERT INTO outbox (body) SELECT 'message ' || n FROM generate_series(1, 12) n")
	times := map[int64]int{} // how often each message was sent
	var mu sync.Mutex
	work := func(id int64) {
		time.Sleep(50 * time.Millisecond) // the mail service answers
		mu.Lock()
		times[id]++
		mu.Unlock()
	}
	start := time.Now()
	var wg sync.WaitGroup
	for range 3 {
		wg.Go(func() {
			for {
				more, err := next(ctx, pool, lock, work)
				if err != nil {
					log.Print(err)
				}
				if !more {
					return
				}
			}
		})
	}
	wg.Wait()
	took := time.Since(start)
	twice := 0
	for _, n := range times {
		if n > 1 {
			twice++
		}
	}
	fmt.Printf("%-24s %2d messages, %2d of them sent more than once, about %.1f s\n", name, len(times), twice, took.Seconds())
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	pool.Exec(ctx, "CREATE TABLE outbox (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, body text NOT NULL, sent_at timestamptz)")

	run(ctx, pool, "no lock", "")
	run(ctx, pool, "FOR UPDATE", "FOR UPDATE")
	run(ctx, pool, "FOR UPDATE SKIP LOCKED", "FOR UPDATE SKIP LOCKED")

	// a worker dies in the middle of its message
	pool.Exec(ctx, "TRUNCATE outbox RESTART IDENTITY")
	pool.Exec(ctx, "INSERT INTO outbox (body) VALUES ('message 1'), ('message 2')")
	take := func(tx pgx.Tx) (id int64) {
		tx.QueryRow(ctx, "SELECT id FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED").Scan(&id)
		return id
	}
	conn, err := pgx.Connect(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	a, _ := conn.Begin(ctx)
	fmt.Println("worker A takes message", take(a))
	b, _ := pool.Begin(ctx)
	fmt.Println("worker B takes message", take(b))
	b.Rollback(ctx)
	conn.Close(ctx) // the process of worker A is gone, it never said a word about it
	time.Sleep(50 * time.Millisecond)
	c, _ := pool.Begin(ctx)
	fmt.Println("A is dead, worker C takes message", take(c))
	c.Rollback(ctx)
}
