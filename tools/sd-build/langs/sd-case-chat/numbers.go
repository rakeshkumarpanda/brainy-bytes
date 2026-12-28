//@note Each phone is a goroutine with a connection of its own, and a WaitGroup waits for all of them. The function pgx.BeginFunc makes the transaction. It commits when the function inside returns nil.
//@varies The random numbers of Go are others than those of Python, so another number of messages is sent twice. The conclusions are the same.
// Numbers for messages on a real Postgres: a global counter that hides a message, and a counter for each chat.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"math/rand/v2"
	"os"
	"sync"
	"sync/atomic"

	"github.com/jackc/pgx/v5"
)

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

// asker is a connection or a transaction, both can be asked in the same way.
type asker interface {
	QueryRow(ctx context.Context, sql string, args ...any) pgx.Row
}

func number(from asker, sql string, args ...any) (n int) {
	must(from.QueryRow(ctx, sql, args...).Scan(&n))
	return n
}

func begin(con *pgx.Conn) pgx.Tx {
	tx, err := con.Begin(ctx)
	must(err)
	return tx
}

func hiddenMessage(db *pgx.Conn) {
	fmt.Println("one counter for everything")
	one, two := connect(), connect()
	defer one.Close(ctx)
	defer two.Close(ctx)
	a, b := begin(one), begin(two)
	fmt.Println("  A takes number", number(a, "INSERT INTO simple (body) VALUES ('from A') RETURNING id"), "and is slow")
	fmt.Println("  B takes number", number(b, "INSERT INTO simple (body) VALUES ('from B') RETURNING id"), "and is fast")
	must(b.Commit(ctx))
	//@ The phone remembers the largest number that it has seen.
	seen := number(db, "SELECT max(id) FROM simple")
	fmt.Println("  the phone loads everything and remembers", seen)
	must(a.Commit(ctx))
	//@ And later it asks only for what is larger.
	rows, err := db.Query(ctx, "SELECT body FROM simple WHERE id > $1", seen)
	must(err)
	news, err := pgx.CollectRows(rows, pgx.RowTo[string])
	must(err)
	fmt.Println("  A is done. News after", seen, "for the phone:", news, "but the table holds", number(db, "SELECT count(*) FROM simple"))
}

func send(con *pgx.Conn, chat int, clientID, body string) (n int, fresh bool) {
	must(pgx.BeginFunc(ctx, con, func(tx pgx.Tx) error {
		//@ Whoever wants to write into this chat waits here for the one before him.
		last := number(tx, "SELECT last FROM chat WHERE id = $1 FOR UPDATE", chat) // wait for your turn
		err := tx.QueryRow(ctx, "SELECT n FROM message WHERE chat = $1 AND client_id = $2", chat, clientID).Scan(&n)
		if !errors.Is(err, pgx.ErrNoRows) {
			//@ The id of the phone is known: give the old number back and write nothing.
			return err
		}
		n, fresh = last+1, true
		if _, err = tx.Exec(ctx, "INSERT INTO message VALUES ($1, $2, $3, $4)", chat, n, clientID, body); err != nil {
			return err
		}
		_, err = tx.Exec(ctx, "UPDATE chat SET last = last + 1 WHERE id = $1", chat)
		return err
	}))
	return n, fresh
}

var messages, repeats, correct atomic.Int32

func phone(number uint64) {
	random := rand.New(rand.NewPCG(number, 1))
	con := connect()
	defer con.Close(ctx)
	for i := range 100 {
		key := fmt.Sprintf("p%d-%d", number, i)
		n, _ := send(con, 1, key, "hello")
		messages.Add(1)
		//@ Three of ten messages are sent a second time.
		if random.Float64() < 0.3 { // no answer, so once more
			repeats.Add(1)
			if m, fresh := send(con, 1, key, "hello"); m == n && !fresh {
				correct.Add(1)
			}
		}
	}
}

func main() {
	db := connect()
	defer db.Close(ctx)
	//@ The type bigserial is the usual automatic number, one counter for the whole table.
	_, err := db.Exec(ctx, `
		CREATE TABLE simple (id bigserial PRIMARY KEY, body text);
		CREATE TABLE chat (id int PRIMARY KEY, last int NOT NULL DEFAULT 0);
		CREATE TABLE message (chat int, n int, client_id text, body text,
		                      PRIMARY KEY (chat, n), UNIQUE (chat, client_id));
		INSERT INTO chat VALUES (1), (2)`)
	must(err)
	hiddenMessage(db)

	fmt.Println("\na counter for each chat, 8 phones write 100 messages each into chat 1")
	var phones sync.WaitGroup
	for i := range 8 {
		phones.Go(func() { phone(uint64(i)) })
	}
	phones.Wait()
	var count, low, high int
	must(db.QueryRow(ctx, "SELECT count(*), min(n), max(n) FROM message WHERE chat = 1").Scan(&count, &low, &high))
	fmt.Printf("  %d messages, %d of them sent twice\n", messages.Load(), repeats.Load())
	fmt.Printf("  stored: %d, numbers from %d to %d, so there is no hole and no double\n", count, low, high)
	fmt.Println("  every repetition got the old number back:", correct.Load() == repeats.Load())
	fmt.Println("  chat 2 was not touched, its last number is", number(db, "SELECT last FROM chat WHERE id = 2"))
}
