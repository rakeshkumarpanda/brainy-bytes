// 3.1 Database basics for design
// Program "shared_file" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run shared_file.go.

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
		n := readStock()
		bothAreHere()
		writeStock(n-1, name)
	}
}

func sellFromDatabase(string) {
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)
	for range 5 {
		bothAreHere()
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
	twoAssistants(sellFromDatabase)
	var left int
	must(db.QueryRow(ctx, "SELECT stock FROM book").Scan(&left))
	fmt.Println("Postgres: 10 books sold, stock went from 100 to", left)
}
