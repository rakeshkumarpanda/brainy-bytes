// @note The database does the work, and Go compares two positions of the write ahead log. The type of a position is pg_lsn, which the program reads as text.
// The same 280,000 rows with keys that grow, and with random keys. We compare the size of the index and the log.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

var fill = []struct{ table, sql string }{
	{"growing", "INSERT INTO growing SELECT n, 'x' FROM generate_series($1::bigint, $2::bigint) n"},
	// multiplying by a large odd number scatters the keys over the whole range and repeats none of them
	//@ Scattered keys without repetition. A real UUID would be twice as long and would make the difference larger.
	{"random", "INSERT INTO random SELECT (n * 2654435761) % 4294967296, 'x' FROM generate_series($1::bigint, $2::bigint) n"},
}

var (
	ctx = context.Background()
	db  *pgx.Conn
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func exec(sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	//@ A small addition that comes with Postgres and looks into the pages of an index.
	exec("CREATE EXTENSION pgstattuple") // reports how full the pages of an index are
	exec("CREATE TABLE growing (id bigint PRIMARY KEY, note text)")
	exec("CREATE TABLE random  (id bigint PRIMARY KEY, note text)")
	for _, f := range fill {
		written := 0
		//@ We play a server that runs for a long time and makes a checkpoint now and then.
		exec("CHECKPOINT")
		for part := range 14 { // fourteen portions of 20,000 rows
			var before string
			//@ The position in the write ahead log. The difference between two positions is the amount written.
			must(db.QueryRow(ctx, "SELECT pg_current_wal_insert_lsn()::text").Scan(&before))
			exec(f.sql, part*20000+1, part*20000+20000)
			var bytes int
			must(db.QueryRow(ctx, "SELECT pg_wal_lsn_diff(pg_current_wal_insert_lsn(), $1::text::pg_lsn)::bigint", before).Scan(&bytes))
			written += bytes
			exec("CHECKPOINT")
		}
		var pages int
		var density float64
		//@ How many leaf pages there are and how full they are.
		must(db.QueryRow(ctx, "SELECT leaf_pages, avg_leaf_density FROM pgstatindex($1::text)", f.table+"_pkey").Scan(&pages, &density))
		fmt.Printf("%-8s keys: index has %5s leaf pages, %.0f%% full, log written %5.0f MB\n",
			f.table, thousands(pages), density, float64(written)/1e6)
	}
}
