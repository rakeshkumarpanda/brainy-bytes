package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"math/rand/v2"
	"os"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
)

// retry runs do in a serializable transaction, and again when Postgres asks for it.
func retry(ctx context.Context, pool *pgxpool.Pool, tries int, do func(pgx.Tx) error) (int, error) {
	for n := 1; ; n++ {
		err := pgx.BeginTxFunc(ctx, pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, do)
		var pg *pgconn.PgError
		again := errors.As(err, &pg) && (pg.Code == "40001" || pg.Code == "40P01")
		if !again || n == tries {
			return n, err
		}
		time.Sleep(time.Duration(rand.IntN(10*n)) * time.Millisecond)
	}
}

func main() {
	ctx := context.Background()
	pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	pool.Exec(ctx, "CREATE TABLE accounts (id int PRIMARY KEY, balance int NOT NULL)")
	pool.Exec(ctx, "INSERT INTO accounts VALUES (1, 0)")

	for _, tries := range []int{1, 50} {
		pool.Exec(ctx, "UPDATE accounts SET balance = 0")
		var wg sync.WaitGroup
		var failed, extra atomic.Int32
		for range 20 {
			wg.Go(func() {
				n, err := retry(ctx, pool, tries, func(tx pgx.Tx) error {
					var b int
					if err := tx.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&b); err != nil {
						return err
					}
					_, err := tx.Exec(ctx, "UPDATE accounts SET balance = $1 WHERE id = 1", b+10)
					return err
				})
				extra.Add(int32(n - 1))
				if err != nil {
					failed.Add(1)
				}
			})
		}
		wg.Wait()
		var b int
		pool.QueryRow(ctx, "SELECT balance FROM accounts WHERE id = 1").Scan(&b)
		ok := 20 - int(failed.Load())
		fmt.Printf("up to %d tries: %d of 20 saved, balance %d (%d x 10), retries needed: %t\n", tries, ok, b, ok, extra.Load() > 0)
	}
}
