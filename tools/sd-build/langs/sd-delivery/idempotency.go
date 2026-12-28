//@note The database work is one transaction. pgx.BeginFunc begins it, commits it when the function returns without an error and rolls it back otherwise. A handler that panics with http.ErrAbortHandler cuts the connection without an answer.
// A payment server that can be asked twice. The client loses an answer, clicks twice and makes mistakes.
package main

import (
	"cmp"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strings"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

type Answer struct {
	status int
	body   string
}

type Shop struct{ db *pgxpool.Pool }

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func (s *Shop) pay(ctx context.Context, key string, raw []byte) (answer Answer, err error) {
	//@ The same content gives the same hash.
	hash := sha256.Sum256(raw)
	fingerprint := hex.EncodeToString(hash[:])
	//@ Everything in this function is committed together or not at all.
	err = pgx.BeginFunc(ctx, s.db, func(tx pgx.Tx) error {
		//@ Claim the key. If another transaction holds the same key, this line waits for it.
		claim, err := tx.Exec(ctx, "INSERT INTO idempotency VALUES ($1, $2) ON CONFLICT DO NOTHING", key, fingerprint)
		if err != nil {
			return err
		}
		//@ Somebody was here before. Compare and send the stored answer.
		if claim.RowsAffected() == 0 {
			var old string
			row := tx.QueryRow(ctx, "SELECT fingerprint, status, body FROM idempotency WHERE key = $1", key)
			err := row.Scan(&old, &answer.status, &answer.body)
			if old != fingerprint {
				answer = Answer{422, `{"error": "key was used for another request"}`}
			}
			return err
		}
		var order struct{ Rupees int }
		if err := json.Unmarshal(raw, &order); err != nil {
			return err
		}
		row := tx.QueryRow(ctx, "INSERT INTO payment (rupees) VALUES ($1) RETURNING id", order.Rupees)
		var number int
		if err := row.Scan(&number); err != nil {
			return err
		}
		answer = Answer{201, fmt.Sprintf(`{"payment": %d}`, number)}
		//@ The answer is saved in the same transaction as the payment.
		_, err = tx.Exec(ctx, "UPDATE idempotency SET status = $1, body = $2 WHERE key = $3", answer.status, answer.body, key)
		return err
	})
	return answer, err
}

func (s *Shop) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	raw, err := io.ReadAll(r.Body)
	answer := Answer{400, `{"error": "Idempotency-Key is missing"}`}
	if key := r.Header.Get("Idempotency-Key"); key != "" && err == nil {
		answer, err = s.pay(r.Context(), key, raw)
	}
	if err != nil {
		http.Error(w, err.Error(), http.StatusInternalServerError)
		return
	}
	if r.Header.Get("X-Lose-Answer") != "" {
		//@ The bad phone line.
		panic(http.ErrAbortHandler) // the work is done, the answer never leaves
	}
	w.WriteHeader(answer.status)
	fmt.Fprint(w, answer.body)
}

// count says how many payments the table holds.
func (s *Shop) count(ctx context.Context) string {
	var n int
	must(s.db.QueryRow(ctx, "SELECT count(*) FROM payment").Scan(&n))
	return fmt.Sprint(" payments: ", n)
}

var client = &http.Client{Timeout: 5 * time.Second}

func ask(url string, rupees int, key string, lose bool) string {
	request, err := http.NewRequest("POST", url, strings.NewReader(fmt.Sprintf(`{"rupees": %d}`, rupees)))
	must(err)
	if key != "" {
		request.Header.Set("Idempotency-Key", key)
	}
	if lose {
		request.Header.Set("X-Lose-Answer", "yes")
	}
	response, err := client.Do(request)
	if err != nil {
		return "no answer"
	}
	defer response.Body.Close()
	body, err := io.ReadAll(response.Body)
	if err != nil {
		return "no answer"
	}
	return fmt.Sprintf("%d %s", response.StatusCode, body)
}

func main() {
	ctx := context.Background()
	db, err := pgxpool.New(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	defer db.Close()
	//@ The primary key of the table idempotency is what makes the claim safe.
	_, err = db.Exec(ctx, `CREATE TABLE payment (id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, rupees int);
		CREATE TABLE idempotency (key text PRIMARY KEY, fingerprint text, status int, body text)`)
	must(err)
	address := "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	listener, err := net.Listen("tcp", address)
	must(err)
	shop := &Shop{db}
	server := &http.Server{Handler: shop}
	go server.Serve(listener)
	defer server.Close()
	url := "http://" + address + "/payments"

	//@ One key for one wish. The second try uses it again.
	key := rand.Text() // made once, before the first try
	fmt.Println("first try:        ", ask(url, 500, key, true))
	fmt.Println("second try:       ", ask(url, 500, key, false), shop.count(ctx))

	key = rand.Text()
	answers := make([]string, 5)
	var clicks sync.WaitGroup
	//@ Five goroutines at the same time with the same key.
	for i := range answers {
		clicks.Go(func() { answers[i] = ask(url, 800, key, false) })
	}
	clicks.Wait()
	different := map[string]bool{}
	for _, answer := range answers {
		different[answer] = true
	}
	for answer := range different {
		fmt.Println("five at once:     ", answer, shop.count(ctx))
	}
	fmt.Println("same key, 900:    ", ask(url, 900, key, false))
	fmt.Println("no key:           ", ask(url, 100, "", false))
	fmt.Println("a new key, again 800:", ask(url, 800, rand.Text(), false), shop.count(ctx))
}
