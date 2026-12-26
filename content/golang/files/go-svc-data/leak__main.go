package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

func main() {
	ctx := context.Background()
	cfg, err := pgxpool.ParseConfig(os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	cfg.MaxConns = 2
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		log.Fatal(err)
	}

	for i := 1; i <= 3; i++ {
		wait, cancel := context.WithTimeout(ctx, 300*time.Millisecond)
		rows, err := pool.Query(wait, "SELECT generate_series(1, 3)")
		if err != nil {
			fmt.Printf("query %d: %v\n", i, err)
		} else {
			rows.Next() // read one row, then forget rows.Close()
			fmt.Printf("query %d: got a row, connections in use: %d\n", i, pool.Stat().AcquiredConns())
		}
		_ = cancel // kept open on purpose, cancel would hide the leak
	}
}
