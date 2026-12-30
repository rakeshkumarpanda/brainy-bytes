//@note The encryption comes from the packages crypto/aes and crypto/cipher, as in the program of lesson two.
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
	//@ Only the private part is encrypted.
	private := gcm(key).Seal(nonce, nonce, must(json.Marshal(p)), []byte(strconv.Itoa(customer)))
	must(db.Exec(ctx, "INSERT INTO events (customer, cents, private) VALUES ($1, $2, $3)", customer, cents, private))
}

func show(events []event, keys map[int][]byte) {
	for _, e := range events {
		who := person{Name: "(forgotten)"}
		//@ Without a key the event is still there, but the name is not.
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
	//@ A small table with one key for each customer.
	must(db.Exec(ctx, "CREATE TABLE keys (customer int PRIMARY KEY, key bytea)"))
	must(db.Exec(ctx, "CREATE TABLE events (id serial PRIMARY KEY, customer int, cents int, private bytea)"))
	//@ The database itself forbids changes of events.
	must(db.Exec(ctx, "CREATE FUNCTION no() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'events are never changed'; END $$"))
	must(db.Exec(ctx, "CREATE TRIGGER fixed BEFORE UPDATE OR DELETE ON events FOR EACH ROW EXECUTE FUNCTION no()"))

	buy(db, 1, person{"Asha", "Lake Road"}, 900)
	buy(db, 2, person{"Ben", "Hill Street"}, 400)
	buy(db, 2, person{"Ben", "Hill Street"}, 250)
	//@ What the backup contains: the events, and in the bad case the keys as well.
	backup, backupWithKeys := events(db), keys(db)
	//@ The simple way is closed.
	_, err := db.Exec(ctx, "DELETE FROM events WHERE customer = 2")
	var refused *pgconn.PgError
	if errors.As(err, &refused) {
		fmt.Println("delete the rows:", refused.Message)
	}

	//@ One row is deleted. The events are not touched.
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
	//@ What happens if the keys were in the same backup.
	show(backup, backupWithKeys)
}
