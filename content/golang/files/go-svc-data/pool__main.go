package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"sync"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

func main() {
	ctx := context.Background()
	cfg, err := pgxpool.ParseConfig(os.Getenv("DATABASE_URL"))
	if err != nil {
		log.Fatal(err)
	}
	cfg.MaxConns = 3
	cfg.MinConns = 1
	cfg.MaxConnLifetime = 30 * time.Minute
	cfg.MaxConnIdleTime = 5 * time.Minute

	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		log.Fatal(err)
	}
	defer pool.Close()
	if err := pool.Ping(ctx); err != nil {
		log.Fatal("database not reachable: ", err)
	}

	var version string
	pool.QueryRow(ctx, "SHOW server_version").Scan(&version)
	fmt.Println("connected to PostgreSQL", version)

	start := time.Now()
	var wg sync.WaitGroup
	for i := 1; i <= 9; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			// each query holds a connection for 200 ms
			if _, err := pool.Exec(ctx, "SELECT pg_sleep(0.2)"); err != nil {
				log.Print(err)
			}
		}()
	}
	wg.Wait()
	took := time.Since(start).Round(100 * time.Millisecond)

	s := pool.Stat()
	fmt.Printf("9 queries of 200 ms with MaxConns %d took about %v\n", s.MaxConns(), took)
	fmt.Println("acquires:", s.AcquireCount(), " had to wait:", s.EmptyAcquireCount(), " open conns:", s.TotalConns())
}
