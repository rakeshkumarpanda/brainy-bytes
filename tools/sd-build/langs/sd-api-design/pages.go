//@note pgx reads the rows straight into structs with CollectRows and RowToStructByPos. An empty text as the cursor means the first page, and an empty text as the next cursor means that nothing follows.
//@varies The text inside the cursor is written a little differently here, so its packed letters are others than in the Python version. It carries the same time and the same number.
// Two ways to turn pages over the same 200,000 orders in a real Postgres.
package main

import (
	"context"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
)

const (
	offset = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT $1 OFFSET $2"
	first  = "SELECT id, placed FROM orders ORDER BY placed DESC, id DESC LIMIT $1"
	//@ The pair comparison jumps to the right place in the index.
	after  = "SELECT id, placed FROM orders WHERE (placed, id) < ($1, $2) ORDER BY placed DESC, id DESC LIMIT $3"
)

type Row struct {
	ID     int64
	Placed time.Time
}

type Shop struct {
	ctx context.Context
	db  *pgx.Conn
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func (s *Shop) query(sql string, args ...any) []Row {
	answer, err := s.db.Query(s.ctx, sql, args...)
	must(err)
	rows, err := pgx.CollectRows(answer, pgx.RowToStructByPos[Row])
	must(err)
	return rows
}

func ids(rows []Row) []int64 {
	var list []int64
	for _, row := range rows {
		list = append(list, row.ID)
	}
	return list
}

// blocks counts the pages of 8 kB that Postgres had to look at.
//@ We count blocks and not milliseconds, since blocks are the same on every computer.
func (s *Shop) blocks(sql string, args ...any) int {
	var text []byte
	must(s.db.QueryRow(s.ctx, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+sql, args...).Scan(&text))
	var answer []struct {
		Plan struct {
			Hit  int `json:"Shared Hit Blocks"`
			Read int `json:"Shared Read Blocks"`
		}
	}
	must(json.Unmarshal(text, &answer))
	return answer[0].Plan.Hit + answer[0].Plan.Read
}

// encode makes the cursor: where the last page stopped.
//@ The cursor is packed, so that nobody is tempted to build one by hand.
func encode(row Row) string {
	text, err := json.Marshal([]any{row.Placed.UTC(), row.ID})
	must(err)
	return base64.URLEncoding.EncodeToString(text)
}

func decode(cursor string) (row Row, text string) {
	raw, err := base64.URLEncoding.DecodeString(cursor)
	must(err)
	must(json.Unmarshal(raw, &[]any{&row.Placed, &row.ID}))
	return row, string(raw)
}

func (s *Shop) page(size int, cursor string) ([]int64, string) {
	var rows []Row
	if cursor == "" {
		rows = s.query(first, size+1)
	} else {
		last, _ := decode(cursor)
		rows = s.query(after, last.Placed, last.ID, size+1)
	}
	//@ Fetch one row too many. If it is there, a next page exists.
	if len(rows) <= size {
		return ids(rows), ""
	}
	return ids(rows[:size]), encode(rows[size-1])
}

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	ctx := context.Background()
	dsn := os.Getenv("SD_PG_DSN")
	if dsn == "" {
		dsn = "dbname=postgres"
	}
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)
	run := func(sql string) {
		_, err := db.Exec(ctx, sql)
		must(err)
	}
	run("CREATE TABLE orders (id bigint PRIMARY KEY, placed timestamptz NOT NULL, cups int NOT NULL)")
	run(`INSERT INTO orders SELECT g, timestamptz '2026-01-01' + (g / 3) * interval '1 second', g % 9 + 1
		FROM generate_series(1, 200000) g`) // three orders share each second
	//@ The index has the same order as the list, including the number that breaks ties.
	run("CREATE INDEX newest ON orders (placed DESC, id DESC)")
	run("VACUUM ANALYZE orders")
	shop := &Shop{ctx, db}

	fmt.Println("blocks read for a page of 20 orders")
	for _, deep := range []int{0, 1000, 10_000, 100_000} {
		row := shop.query(offset, 1, deep)[0]
		fmt.Printf("  after %7s orders: offset %5s   cursor %3d\n", thousands(deep), thousands(shop.blocks(offset, 20, deep)), shop.blocks(after, row.Placed, row.ID, 20))
	}

	fmt.Println("a reader turns the page while 2 new orders arrive")
	firstPage := ids(shop.query(offset, 4, 0))
	page, cursor := shop.page(4, "")
	run("INSERT INTO orders VALUES (200001, '2026-02-01', 1), (200002, '2026-02-01', 1)")
	fmt.Println("  offset: page 1", firstPage, " page 2", ids(shop.query(offset, 4, 4)))
	second, _ := shop.page(4, cursor)
	fmt.Println("  cursor: page 1", page, " page 2", second)
	_, text := decode(cursor)
	fmt.Println("  the cursor looks like", cursor)
	fmt.Println("  and means            ", text)

	seen, pages, orders := map[int64]bool{}, 0, 0
	cursor = ""
	for {
		page, cursor = shop.page(5000, cursor)
		for _, id := range page {
			seen[id] = true
		}
		orders += len(page)
		pages++
		if cursor == "" {
			break
		}
	}
	fmt.Printf("walked %d pages, %s orders, each once: %t\n", pages, thousands(orders), orders == 200_002 && len(seen) == orders)
}
