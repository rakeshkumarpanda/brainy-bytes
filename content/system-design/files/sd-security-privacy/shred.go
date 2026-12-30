// 7.8 Security and privacy architecture
// Program "shred" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run shred.go.

// A log that nobody may change, a backup that nobody may change, and a customer who wants to be forgotten.
package main

import (
	"context"
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"os"
	"strconv"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var ctx = context.Background()

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func gcm(key []byte) cipher.AEAD {
	return must(cipher.NewGCM(must(aes.NewCipher(key))))
}

type person struct{ Name, Street string }

type event struct {
	customer, cents int
	private         []byte
}

func events(db *pgx.Conn) []event {
	rows := must(db.Query(ctx, "SELECT customer, cents, private FROM events ORDER BY id"))
	return must(pgx.CollectRows(rows, func(row pgx.CollectableRow) (e event, err error) {
		err = row.Scan(&e.customer, &e.cents, &e.private)
		return e, err
	}))
}

func keys(db *pgx.Conn) map[int][]byte {
	found := map[int][]byte{}
	rows := must(db.Query(ctx, "SELECT customer, key FROM keys"))
	var customer int
	var key []byte
	must(pgx.ForEachRow(rows, []any{&customer, &key}, func() error {
		found[customer] = key
		return nil
	}))
	return found
}

func buy(db *pgx.Conn, customer int, p person, cents int) {
	key := keys(db)[customer]
	if key == nil {
		key = make([]byte, 32)
		rand.Read(key)
		must(db.Exec(ctx, "INSERT INTO keys VALUES ($1, $2)", customer, key))
	}
	nonce := make([]byte, 12)
	rand.Read(nonce)
	private := gcm(key).Seal(nonce, nonce, must(json.Marshal(p)), []byte(strconv.Itoa(customer)))
	must(db.Exec(ctx, "INSERT INTO events (customer, cents, private) VALUES ($1, $2, $3)", customer, cents, private))
}

func show(events []event, keys map[int][]byte) {
	for _, e := range events {
		who := person{Name: "(forgotten)"}
		if key, found := keys[e.customer]; found {
			text := must(gcm(key).Open(nil, e.private[:12], e.private[12:], []byte(strconv.Itoa(e.customer))))
			if err := json.Unmarshal(text, &who); err != nil {
				log.Fatal(err)
			}
		}
		fmt.Printf("   customer %d: %d cents, %s\n", e.customer, e.cents, who.Name)
	}
}

func main() {
	db := must(pgx.Connect(ctx, os.Getenv("SD_PG_DSN")))
	defer db.Close(ctx)
	must(db.Exec(ctx, "CREATE TABLE keys (customer int PRIMARY KEY, key bytea)"))
	must(db.Exec(ctx, "CREATE TABLE events (id serial PRIMARY KEY, customer int, cents int, private bytea)"))
	must(db.Exec(ctx, "CREATE FUNCTION no() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'events are never changed'; END $$"))
	must(db.Exec(ctx, "CREATE TRIGGER fixed BEFORE UPDATE OR DELETE ON events FOR EACH ROW EXECUTE FUNCTION no()"))

	buy(db, 1, person{"Asha", "Lake Road"}, 900)
	buy(db, 2, person{"Ben", "Hill Street"}, 400)
	buy(db, 2, person{"Ben", "Hill Street"}, 250)
	backup, backupWithKeys := events(db), keys(db)
	_, err := db.Exec(ctx, "DELETE FROM events WHERE customer = 2")
	var refused *pgconn.PgError
	if errors.As(err, &refused) {
		fmt.Println("delete the rows:", refused.Message)
	}

	must(db.Exec(ctx, "DELETE FROM keys WHERE customer = 2"))
	fmt.Println("the live system after the key of customer 2 is destroyed")
	show(events(db), keys(db))
	total := 0
	for _, e := range events(db) {
		total += e.cents
	}
	fmt.Println("   sales are still right:", total, "cents")
	fmt.Println("the old backup, opened with the keys of today")
	show(backup, keys(db))
	fmt.Println("the old backup, if the keys were saved in it as well")
	show(backup, backupWithKeys)
}
