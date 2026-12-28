//@note The driver pgx reads a jsonb column straight into a map. The tag omitzero leaves a field without a value out of the JSON, so the struct news carries either the whole document or the changes.
//@varies Go writes JSON without spaces, so the messages are a little smaller than in Python: 46 and 61 bytes for the changes in place of 50 and 67, and 99,939 bytes for the whole document in place of 100,341. The comparison is the same.
// Sync by differences on a real Postgres: a phone in a tunnel, a lost answer, and a tablet that slept too long.
package main

import (
	"cmp"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"maps"
	"os"
	"slices"
	"strings"

	"github.com/jackc/pgx/v5"
)

type card map[string]string // paragraph -> text

type news struct {
	Last    int         `json:"last"`
	Whole   card        `json:"whole,omitzero"`
	Changes [][2]string `json:"changes,omitzero"` // field and value
}

var (
	ctx   = context.Background()
	db    *pgx.Conn
	start = card{}
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func run(sql string, values ...any) {
	_, err := db.Exec(ctx, sql, values...)
	must(err)
}

func push(changeID, field, value string) (n int) {
	must(pgx.BeginFunc(ctx, db, func(tx pgx.Tx) error {
		var last int
		if err := tx.QueryRow(ctx, "SELECT last FROM doc WHERE id = 1 FOR UPDATE").Scan(&last); err != nil {
			return err
		}
		err := tx.QueryRow(ctx, "SELECT n FROM change WHERE doc = 1 AND change_id = $1", changeID).Scan(&n)
		if !errors.Is(err, pgx.ErrNoRows) {
			//@ A repeated change is recognised by its id and gets its old number.
			return err
		}
		n = last + 1
		if _, err = tx.Exec(ctx, "INSERT INTO change VALUES (1, $1, $2, $3, $4)", n, changeID, field, value); err != nil {
			return err
		}
		_, err = tx.Exec(ctx, "UPDATE doc SET last = last + 1, card = jsonb_set(card, ARRAY[$1], to_jsonb($2::text)) WHERE id = 1", field, value)
		return err
	}))
	return n
}

func pull(have int) news {
	var last, oldest int
	var whole card
	must(db.QueryRow(ctx, "SELECT last, oldest, card FROM doc WHERE id = 1").Scan(&last, &oldest, &whole))
	//@ This device is too far behind, the differences no longer exist.
	if have < oldest { // the changes in between are gone
		return news{Last: last, Whole: whole}
	}
	changes := [][2]string{}
	rows, err := db.Query(ctx, "SELECT field, value FROM change WHERE doc = 1 AND n > $1 ORDER BY n", have)
	must(err)
	var change [2]string
	_, err = pgx.ForEachRow(rows, []any{&change[0], &change[1]}, func() error {
		changes = append(changes, change)
		return nil
	})
	must(err)
	return news{Last: last, Changes: changes}
}

type edit struct{ id, field, value string }

type Device struct {
	name       string
	card       card
	have, made int
	waiting    []edit
}

func NewDevice(name string) *Device { return &Device{name: name, card: maps.Clone(start)} }

func (d *Device) Edit(field, value string) {
	d.made++
	d.card[field] = value
	d.waiting = append(d.waiting, edit{fmt.Sprintf("%s-%d", d.name, d.made), field, value})
}

func (d *Device) show(field, value string) {
	//@ News about a field that I have changed myself are not shown.
	if !slices.ContainsFunc(d.waiting, func(e edit) bool { return e.field == field }) { // my own change comes later and wins
		d.card[field] = value
	}
}

func (d *Device) Sync(answerLost bool) {
	got := pull(d.have)
	for field, value := range got.Whole {
		d.show(field, value)
	}
	for _, change := range got.Changes {
		d.show(change[0], change[1])
	}
	d.have = got.Last
	for len(d.waiting) > 0 {
		e := d.waiting[0]
		n := push(e.id, e.field, e.value)
		//@ The change is saved, but the phone does not know it and keeps it in its list.
		if answerLost {
			fmt.Printf("  %s: sent %s, saved as %d, and the answer is lost\n", d.name, e.field, n)
			return
		}
		d.waiting = d.waiting[1:]
		if n == d.have+1 { // otherwise somebody wrote in between: ask again
			d.have = n
		}
	}
	kind := fmt.Sprintf("%d changes", len(got.Changes))
	if got.Whole != nil {
		kind = "the whole document"
	}
	text, err := json.Marshal(got)
	must(err)
	fmt.Printf("  %s: got %s, %s bytes, has up to %d\n", d.name, kind, thousands(len(text)), d.have)
}

// thousands writes 99939 as 99,939.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	defer db.Close(ctx)
	run("CREATE TABLE doc (id int PRIMARY KEY, last int, oldest int, card jsonb)")
	run(`CREATE TABLE change (doc int, n int, change_id text, field text, value text,
	                         PRIMARY KEY (doc, n), UNIQUE (doc, change_id))`)
	for i := 1; i <= 200; i++ { // 200 paragraphs of 500 letters
		start[fmt.Sprintf("p%d", i)] = strings.Repeat("x", 500)
	}
	run("INSERT INTO doc VALUES (1, 0, 0, $1)", start)

	phone, laptop, tablet := NewDevice("phone"), NewDevice("laptop"), NewDevice("tablet")
	fmt.Println("the phone is in a tunnel, both edit")
	phone.Edit("p1", "from the phone")
	phone.Edit("p7", "seven")
	laptop.Edit("p1", "from the laptop")
	laptop.Edit("p2", "two")
	laptop.Edit("p3", "three")
	laptop.Sync(false)
	fmt.Println("the phone comes out, and its first answer is lost")
	phone.Sync(true)
	phone.Sync(false)
	laptop.Sync(false)
	fmt.Printf("  same document: %t and p1 is %q\n", maps.Equal(phone.card, laptop.card), phone.card["p1"])
	var stored int
	must(db.QueryRow(ctx, "SELECT count(*) FROM change").Scan(&stored))
	fmt.Println("  changes stored:", stored, "for 5 edits")
	fmt.Println("old changes are thrown away, then the tablet wakes up")
	//@ The server may forget changes, because the current document contains them.
	run("DELETE FROM change WHERE n <= 4")
	run("UPDATE doc SET oldest = 4")
	tablet.Sync(false)
	fmt.Println("  same document:", maps.Equal(tablet.card, laptop.card))
}
