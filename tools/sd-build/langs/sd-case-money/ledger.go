// A wallet on a double entry ledger, in a real Postgres. The database itself refuses money that comes from nowhere.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"maps"
	"math/rand/v2"
	"os"
	"slices"
	"strings"
	"sync"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

const tables = `
CREATE TABLE account (name text PRIMARY KEY, balance bigint NOT NULL DEFAULT 0, may_go_below_zero bool NOT NULL,
                      //@ A wallet can never fall below zero. Only the account of the bank may.
                      CHECK (may_go_below_zero OR balance >= 0));
CREATE TABLE entry (transfer bigint NOT NULL, account text NOT NULL REFERENCES account, amount bigint NOT NULL, note text);
CREATE FUNCTION adds_up() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    //@ The heart of the ledger: all lines of a transfer together are zero.
    IF (SELECT sum(amount) FROM entry WHERE transfer = NEW.transfer) <> 0 THEN
        RAISE EXCEPTION 'transfer % does not add up to zero', NEW.transfer;
    END IF;
    RETURN NULL;
END $$;
//@ Checked at the end of the transaction, since after the first line the sum cannot be zero yet.
CREATE CONSTRAINT TRIGGER adds_up AFTER INSERT ON entry DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION adds_up();
CREATE INDEX ON entry (transfer);
//@ A line that has been written stays as it is. The database ignores every attempt to change it.
CREATE RULE no_update AS ON UPDATE TO entry DO INSTEAD NOTHING;
CREATE RULE no_delete AS ON DELETE TO entry DO INSTEAD NOTHING;
INSERT INTO account (name, may_go_below_zero) VALUES
    ('bank', true), ('asha', false), ('bela', false), ('chen', false), ('shop', false), ('fees', false);
`

var ctx = context.Background()

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	con, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	return con
}

// transfer gets the lines as account -> amount in paise. Plus means the account gets it, minus means it gives it.
func transfer(con *pgx.Conn, number int, lines map[string]int, note string) error {
	return pgx.BeginFunc(ctx, con, func(tx pgx.Tx) error {
		//@ Always the same order of accounts, so two transfers never wait for each other in a circle.
		for _, name := range slices.Sorted(maps.Keys(lines)) { // always in the same order, so no deadlock
			if _, err := tx.Exec(ctx, "UPDATE account SET balance = balance + $1 WHERE name = $2", lines[name], name); err != nil {
				return err
			}
			if _, err := tx.Exec(ctx, "INSERT INTO entry VALUES ($1, $2, $3, $4)", number, name, lines[name], note); err != nil {
				return err
			}
		}
		return nil
	})
}

func balances(db *pgx.Conn) string {
	rows, err := db.Query(ctx, "SELECT name, balance FROM account ORDER BY name")
	must(err)
	var all []string
	var name string
	var balance int
	_, err = pgx.ForEachRow(rows, []any{&name, &balance}, func() error {
		all = append(all, fmt.Sprintf("%s %.2f", name, float64(balance)/100))
		return nil
	})
	must(err)
	return strings.Join(all, ", ")
}

func busy(seed int) {
	dice := rand.New(rand.NewPCG(uint64(seed), 7))
	friends := []string{"asha", "bela", "chen"}
	con := connect()
	defer con.Close(ctx)
	for n := range 100 {
		dice.Shuffle(3, func(i, j int) { friends[i], friends[j] = friends[j], friends[i] })
		amount := 1 + dice.IntN(29_999)
		err := transfer(con, 1000*seed+n, map[string]int{friends[0]: -amount, friends[1]: amount}, "between friends")
		var broken *pgconn.PgError
		if errors.As(err, &broken) && broken.Code == "23514" { // 23514 is the code of a broken check
			continue // not enough money, nothing happened
		}
		must(err)
	}
}

func main() {
	db := connect()
	defer db.Close(ctx)
	_, err := db.Exec(ctx, tables)
	must(err)
	must(transfer(db, 1, map[string]int{"bank": -100_000, "asha": 100_000}, "Asha loads her wallet"))
	must(transfer(db, 2, map[string]int{"asha": -45_000, "shop": 44_100, "fees": 900}, "teapot, 2 percent fee"))
	fmt.Println(balances(db))

	for i, lines := range []map[string]int{{"asha": -90_000, "shop": 90_000}, {"asha": -100, "shop": 99}} {
		var refused *pgconn.PgError
		if err := transfer(db, 3+i, lines, "wrong"); !errors.As(err, &refused) {
			log.Fatal("this transfer was not refused by the database: ", err)
		}
		fmt.Printf("transfer %d refused: %s\n", 3+i, strings.Replace(refused.Message, `new row for relation "account" violates `, "", 1))
	}

	must(transfer(db, 5, map[string]int{"shop": -44_100, "fees": -900, "asha": 45_000}, "takes back transfer 2"))
	fmt.Println(balances(db))

	var crowd sync.WaitGroup
	for seed := 1; seed <= 8; seed++ {
		crowd.Go(func() { busy(seed) })
	}
	crowd.Wait()
	var total, lowest, wrong int
	must(db.QueryRow(ctx, "SELECT sum(balance)::bigint, min(balance) FILTER (WHERE name <> 'bank') FROM account").Scan(&total, &lowest))
	must(db.QueryRow(ctx, `SELECT count(*) FROM account a WHERE balance <>
	                       (SELECT coalesce(sum(amount), 0) FROM entry e WHERE e.account = a.name)`).Scan(&wrong))
	fmt.Println("after 800 attempts by 8 goroutines: sum of all accounts", total)
	fmt.Println("any wallet below zero?", lowest < 0, "  balances that do not match their entries:", wrong)
}
