// 8.7 Design payments, a wallet and a stock exchange
// Program "pay" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run pay.go.

// One payment, a server that dies at the worst moment, and a customer who presses again. Real HTTP, real Postgres.
package main

import (
	"bytes"
	"cmp"
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"sync"

	"github.com/jackc/pgx/v5"
)

var (
	ctx      = context.Background()
	db       *pgx.Conn
	address  = "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	errCrash = errors.New("the server died after the bank had said yes")
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

type charge struct {
	Ref    string `json:"ref,omitempty"`
	Amount int    `json:"amount,omitempty"`
}

// Bank is another company. It remembers keys too.
type Bank struct {
	guard sync.Mutex
	done  map[string]charge
}

func (b *Bank) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	var body charge
	if err := json.NewDecoder(r.Body).Decode(&body); err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return
	}
	b.guard.Lock()
	defer b.guard.Unlock()
	key := cmp.Or(r.Header.Get("Idempotency-Key"), fmt.Sprint("no key ", len(b.done)))
	if _, known := b.done[key]; !known {
		b.done[key] = charge{Ref: fmt.Sprint("ref-", len(b.done)+1), Amount: body.Amount}
	}
	if err := json.NewEncoder(w).Encode(charge{Ref: b.done[key].Ref}); err != nil {
		log.Print(err)
	}
}

func (b *Bank) taken() float64 {
	b.guard.Lock()
	defer b.guard.Unlock()
	sum := 0
	for _, one := range b.done {
		sum += one.Amount
	}
	return float64(sum) / 100
}

func askBank(amount int, key string) (string, error) {
	body, err := json.Marshal(charge{Amount: amount})
	if err != nil {
		return "", err
	}
	request, err := http.NewRequest("POST", "http://"+address+"/charge", bytes.NewReader(body))
	if err != nil {
		return "", err
	}
	if key != "" {
		request.Header.Set("Idempotency-Key", key)
	}
	answer, err := http.DefaultClient.Do(request)
	if err != nil {
		return "", err
	}
	defer answer.Body.Close()
	var got charge
	err = json.NewDecoder(answer.Body).Decode(&got)
	return got.Ref, err
}

func careless(amount int, crash bool) (status int, text string, err error) {
	ref, err := askBank(amount, "")
	if err == nil && crash {
		err = errCrash
	}
	return 200, ref, err
}

func careful(key string, amount int, crash bool) (status int, text string, err error) {
	body := fmt.Sprintf("%x", sha256.Sum256(fmt.Append(nil, amount)))[:12]
	_, err = db.Exec(ctx, "INSERT INTO payment VALUES ($1, $2, 'started') ON CONFLICT DO NOTHING", key, body) // 1. write the intention
	if err != nil {
		return 0, "", err
	}
	var old, state, ref string
	err = db.QueryRow(ctx, "SELECT body, state, coalesce(bank_ref, '') FROM payment WHERE key = $1", key).Scan(&old, &state, &ref)
	if err != nil {
		return 0, "", err
	}
	if old != body {
		return 422, "this key belongs to another request", nil
	}
	if state == "done" {
		return 200, ref + " (the stored answer)", nil
	}
	ref, err = askBank(amount, key) // 2. ask the bank, with the same key every time
	if err != nil {
		return 0, "", err
	}
	if crash {
		return 0, "", errCrash
	}
	err = pgx.BeginFunc(ctx, db, func(tx pgx.Tx) error { // 3. result and entries together
		won, err := tx.Exec(ctx, "UPDATE payment SET state = 'done', bank_ref = $1 WHERE key = $2 AND state = 'started'", ref, key)
		if err == nil && won.RowsAffected() == 1 {
			_, err = tx.Exec(ctx, "INSERT INTO entry VALUES ($1, 'customer', $2), ($1, 'shop', $3)", key, -amount, amount)
		}
		return err
	})
	return 200, ref, err
}

func press(times int, way func(crash bool) (int, string, error)) {
	for n := 1; n <= times; n++ {
		status, text, err := way(n == 1)
		if errors.Is(err, errCrash) {
			fmt.Printf("  press %d: no answer, %v\n", n, err)
			continue
		}
		must(err)
		fmt.Printf("  press %d: %d %s\n", n, status, text)
	}
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	defer db.Close(ctx)
	_, err = db.Exec(ctx, `
		CREATE TABLE payment (key text PRIMARY KEY, body text NOT NULL, state text NOT NULL, bank_ref text);
		CREATE TABLE entry (key text NOT NULL, account text NOT NULL, amount bigint NOT NULL)`)
	must(err)

	bank := &Bank{done: map[string]charge{}}
	listener, err := net.Listen("tcp", address)
	must(err)
	server := &http.Server{Handler: bank}
	go server.Serve(listener)
	defer server.Close()

	fmt.Println("without a key")
	press(2, func(crash bool) (int, string, error) { return careless(45_000, crash) })
	fmt.Println("  the bank took", bank.taken())

	clear(bank.done)
	fmt.Println("with a key")
	press(3, func(crash bool) (int, string, error) { return careful("k-5f0c", 45_000, crash) })
	var entries int
	must(db.QueryRow(ctx, "SELECT count(*) FROM entry").Scan(&entries))
	fmt.Println("  the bank took", bank.taken(), "  entries in our ledger:", entries)
	status, text, err := careful("k-5f0c", 99_000, false)
	must(err)
	fmt.Println("  same key, other amount:", status, text)
}
