// @note The two assistants are two goroutines. Go needs no special barrier here. An unbuffered channel hands a value over only when a sender and a receiver are both there, so it is a meeting point for two. The text speaks of line 29, which is the line with UPDATE in this version.
// Two shop assistants sell the same book at the same moment, five times. First the stock is a number in a file,
// then it is a row in Postgres.
package main

import (
	"cmp"
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"path/filepath"
	"sync"

	"github.com/jackc/pgx/v5"
)

type stock struct {
	Stock int `json:"stock"`
}

var (
	ctx  = context.Background()
	dsn  = cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres")
	path string
	meet = make(chan struct{}) // makes the two assistants act at the same moment
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// bothAreHere returns when the other assistant has called it too. One of them sends and the other receives.
func bothAreHere() {
	//@ This is the barrier. Both goroutines must arrive before either goes on.
	select {
	case meet <- struct{}{}:
	case <-meet:
	}
}

func readStock() int {
	data, err := os.ReadFile(path)
	must(err)
	var s stock
	must(json.Unmarshal(data, &s))
	return s.Stock
}

func writeStock(n int, name string) {
	data, err := json.Marshal(stock{n})
	must(err)
	must(os.WriteFile(path+name, data, 0o600))
	must(os.Rename(path+name, path))
}

func sellFromFile(name string) {
	for range 5 {
		bothAreHere()
		//@ Read the whole file and pick the number out of it.
		n := readStock()
		bothAreHere()
		//@ Write the new number. Whoever writes last wins, and the other sale disappears.
		writeStock(n-1, name)
	}
}

func sellFromDatabase(string) {
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)
	for range 5 {
		bothAreHere()
		//@ We send the change itself, minus one, and not a number that we calculated.
		_, err := db.Exec(ctx, "UPDATE book SET stock = stock - 1 WHERE title = 'Dune'")
		must(err)
	}
}

func twoAssistants(job func(name string)) {
	var people sync.WaitGroup
	people.Go(func() { job(".first") })
	people.Go(func() { job(".second") })
	people.Wait()
}

func main() {
	folder, err := os.MkdirTemp("", "shop")
	must(err)
	path = filepath.Join(folder, "stock.json")
	writeStock(100, ".new")
	twoAssistants(sellFromFile)
	fmt.Println("file:     10 books sold, stock went from 100 to", readStock())

	db, err := pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)
	_, err = db.Exec(ctx, "CREATE TABLE book (title text, stock integer); INSERT INTO book VALUES ('Dune', 100)")
	must(err)
	//@ The same two assistants, the same ten sales, now through the database.
	twoAssistants(sellFromDatabase)
	var left int
	must(db.QueryRow(ctx, "SELECT stock FROM book").Scan(&left))
	fmt.Println("Postgres: 10 books sold, stock went from 100 to", left)
}
