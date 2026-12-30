//@note A channel with room for all connections is already a pool, because taking from an empty channel waits. The package pgxpool of pgx is a complete one, and there the context sets the limit for waiting.
// What a connection costs, and what the size of a pool really decides. On a real Postgres.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
)

var ctx = context.Background()

func connect() *pgx.Conn {
	conn, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	check(err)
	return conn
}

func check(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

type Pool struct{ free chan *pgx.Conn }

func newPool(size int) Pool {
	pool := Pool{make(chan *pgx.Conn, size)}
	for range size {
		pool.free <- connect()
	}
	return pool
}

func (p Pool) run(work func(*pgx.Conn) error) error {
	select { // stand in line, but not for ever
	case conn := <-p.free:
		//@ The connection must go back, whatever happened. A connection that never returns is called a leak.
		defer func() { p.free <- conn }() // give it back, also after an error
		return work(conn)
	//@ Whoever finds the shelf empty waits here. Without a limit it would wait for ever.
	case <-time.After(5 * time.Second):
		return errors.New("no connection was free")
	}
}

func (p Pool) close() {
	close(p.free)
	for conn := range p.free {
		check(conn.Close(ctx))
	}
}

func execute(conn *pgx.Conn, sql string) error {
	_, err := conn.Exec(ctx, sql)
	return err
}

// 60 requests arrive together. How long until the last one is done?
func crowd(size int, job func(Pool) error) float64 {
	pool := newPool(size)
	defer pool.close()
	start := time.Now()
	var people sync.WaitGroup
	for range 60 {
		people.Go(func() { check(job(pool)) })
	}
	people.Wait()
	return time.Since(start).Seconds()
}

func query(conn *pgx.Conn) error {
	return execute(conn, "SELECT pg_sleep(0.02)") // a query of 20 ms
}

func tidy(pool Pool) error {
	//@ Tidy: the query, then the connection goes back.
	err := pool.run(query)
	//@ The slow talk happens without a connection.
	time.Sleep(80 * time.Millisecond) // talk to another service, without a connection
	return err
}

func greedy(pool Pool) error {
	//@ Greedy: query and talk both happen while the connection is held.
	return pool.run(func(conn *pgx.Conn) error {
		err := query(conn)
		time.Sleep(80 * time.Millisecond) // the same talk, with the connection in the hand
		return err
	})
}

func main() {
	start := time.Now()
	for range 100 {
		conn := connect()
		check(execute(conn, "SELECT 1"))
		check(conn.Close(ctx))
	}
	fresh := time.Since(start)

	pool := newPool(1)
	start = time.Now()
	for range 100 {
		check(pool.run(func(conn *pgx.Conn) error { return execute(conn, "SELECT 1") }))
	}
	kept := time.Since(start)
	pool.close()
	fmt.Println("100 queries, each with a new connection, are more than 10 times slower:", fresh > 10*kept)

	for _, size := range []int{2, 6, 20} {
		fmt.Printf("pool of %2d: tidy %.1f s, greedy %.1f s\n", size, crowd(size, tidy), crowd(size, greedy))
	}
}
