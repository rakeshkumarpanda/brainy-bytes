//@note pgx brings a finished pool, pgxpool, and real programs use that one. Here it is written by hand, so that you can see how little is in it: a channel with room for all connections. Taking from an empty channel waits. The 400 clients are goroutines.
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var ctx = context.Background()

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() (*pgx.Conn, error) {
	dsn := os.Getenv("SD_PG_DSN")
	if dsn == "" {
		dsn = "host=127.0.0.1 user=postgres dbname=postgres"
	}
	return pgx.Connect(ctx, dsn)
}

// first returns the first value of the first row.
func first(c *pgx.Conn, sql string) any {
	rows, err := c.Query(ctx, sql)
	must(err)
	value, err := pgx.CollectExactlyOneRow(rows, pgx.RowTo[any])
	must(err)
	return value
}

// 2. A pool. Connections that are lent out and given back.
//@ The whole pool is a channel of free connections.
type Pool chan *pgx.Conn

func NewPool(size int) Pool {
	free := make(Pool, size)
	for range size {
		c, err := connect()
		must(err)
		free <- c
	}
	return free
}

func (free Pool) Run(sql string) any {
	//@ Waiting happens here, in an orderly line, and not inside the database.
	c := <-free // waits here if all of them are lent out
	defer func() { free <- c }()
	return first(c, sql)
}

func (free Pool) Close() {
	for range cap(free) {
		must((<-free).Close(ctx))
	}
}

func fresh(sql string) any {
	c, err := connect()
	must(err)
	defer c.Close(ctx)
	return first(c, sql)
}

func measure(work func(sql string) any, n int) time.Duration {
	began := time.Now()
	for range n {
		work("SELECT 1")
	}
	return time.Since(began) / time.Duration(n)
}

func main() {
	// 1. How many can come in at all?
	var guests []*pgx.Conn
	var refused *pgconn.PgError
	//@ Open connections until the server says no.
	for refused == nil {
		guest, err := connect()
		if err == nil {
			guests = append(guests, guest)
		} else if !errors.As(err, &refused) {
			log.Fatal(err)
		}
	}
	fmt.Printf("%d connections were opened, the next one: %s\n", len(guests), refused.Message)
	for _, guest := range guests {
		must(guest.Close(ctx))
	}
	time.Sleep(500 * time.Millisecond)

	pool := NewPool(10)
	defer pool.Close()
	slow, fast := measure(fresh, 100), measure(pool.Run, 100)
	fmt.Println("SELECT 1 with a new connection takes at least 5 times as long as with one from the pool:", slow > 5*fast)

	// 3. 400 clients at the same moment, ten connections
	answers := make(chan any)
	for range 400 {
		go func() { answers <- pool.Run("SELECT pg_backend_pid()") }()
	}
	processes := map[any]bool{}
	for range 400 {
		processes[<-answers] = true
	}
	fmt.Println("400 clients were served by at most ten processes of Postgres:", len(processes) <= 10)

	// 4. What the next client finds in a shared connection
	one := NewPool(1)
	defer one.Close()
	fmt.Println("client B before:            ", one.Run("SHOW statement_timeout"))
	//@ The third argument false means for the whole session.
	one.Run("SELECT set_config('statement_timeout', '50ms', false)") // client A changes the session
	fmt.Println("client B after client A:    ", one.Run("SHOW statement_timeout"))
	one.Run("SELECT set_config('statement_timeout', '0', false)")
	//@ And true means only until the end of the transaction, like SET LOCAL.
	one.Run("SELECT set_config('statement_timeout', '50ms', true)") // true: only for this transaction
	fmt.Println("with a setting that is local:", one.Run("SHOW statement_timeout"))
}
