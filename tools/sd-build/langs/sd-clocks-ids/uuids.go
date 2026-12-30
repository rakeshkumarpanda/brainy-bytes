//@note A UUID is only an array of 16 bytes, so the program builds both kinds itself. Real programs use the package github.com/google/uuid. pgx offers COPY as the method CopyFrom.
//@varies The random numbers are others in each run, so the examples and the counts for v4 differ a little.
// The same 200,000 rows with a random key and with a key that begins with the time.
package main

import (
	"context"
	"crypto/rand"
	"encoding/binary"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

const rows = 200_000

type UUID [16]byte

func (u UUID) String() string {
	return fmt.Sprintf("%x-%x-%x-%x-%x", u[:4], u[4:6], u[6:8], u[8:10], u[10:])
}

// random gives 16 random bytes with the marks for the version and the variant.
func random(version byte) (u UUID) {
	rand.Read(u[:])
	u[6] = version<<4 | u[6]&0x0f
	u[8] = 0b10<<6 | u[8]&0x3f
	return u
}

func v4() UUID { return random(4) }

// v7 follows RFC 9562: 48 bits of time, 4 bits version, 12 random bits, 2 bits variant, 62 random bits.
func v7(ms uint64) UUID {
	//@ The layout from the standard: time, version, 12 random bits, variant, 62 random bits.
	u := random(7)
	copy(u[:6], binary.BigEndian.AppendUint64(nil, ms)[2:])
	return u
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func one[T any](ctx context.Context, db *pgx.Conn, sql string) T {
	var value T
	must(db.QueryRow(ctx, sql).Scan(&value))
	return value
}

func main() {
	dsn := os.Getenv("SD_PG_DSN")
	if dsn == "" {
		dsn = "dbname=postgres user=postgres host=127.0.0.1"
	}
	ctx := context.Background()
	db, err := pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)

	fmt.Println("example v4:", v4())
	fmt.Println("example v7:", v7(1_765_000_000_000), "and one second later", v7(1_765_000_001_000).String()[:13]+"...")
	fmt.Println()
	fmt.Println("key    index   rows per page   pages touched by the last 1,000 rows   log written")
	for _, name := range []string{"v4", "v7"} {
		_, err := db.Exec(ctx, fmt.Sprintf("CREATE TABLE %s (id uuid PRIMARY KEY, n int)", name))
		must(err)
		start := one[string](ctx, db, "SELECT pg_current_wal_lsn()::text")
		for part := 0; part < rows; part += 1000 {
			//@ COPY is the quickest way to bring rows into Postgres.
			_, err := db.CopyFrom(ctx, pgx.Identifier{name}, []string{"id", "n"}, pgx.CopyFromSlice(1000, func(i int) ([]any, error) {
				n := part + i
				if name == "v4" {
					return []any{v4(), n}, nil
				}
				return []any{v7(1_765_000_000_000 + uint64(n)), n}, nil
			}))
			must(err)
		}
		written := one[float64](ctx, db, fmt.Sprintf("SELECT pg_wal_lsn_diff(pg_current_wal_lsn(), '%s')::float8", start))
		size := one[int](ctx, db, fmt.Sprintf("SELECT pg_relation_size('%s_pkey')", name))
		//@ An official extension that lets us look into the pages of an index.
		_, err = db.Exec(ctx, "CREATE EXTENSION IF NOT EXISTS pageinspect")
		must(err)
		pages := size / 8192
		//@ All entries of one page. We count the pages in which one of the last 1,000 rows is found.
		touched := one[int](ctx, db, fmt.Sprintf(`
			WITH leaf AS (SELECT p, (bt_page_stats('%[1]s_pkey', p)).type AS t FROM generate_series(1, %[2]d) p)
			SELECT count(DISTINCT p) FROM leaf, LATERAL bt_page_items('%[1]s_pkey', p) i
			WHERE t = 'l' AND i.htid IN (SELECT ctid FROM %[1]s WHERE n >= %[3]d)`, name, pages-1, rows-1000))
		fmt.Printf("%s   %5.1f MB  %10.0f   %17d of %4d   %18.0f MB\n", name, float64(size)/1e6, rows/float64(pages), touched, pages, written/1e6)
	}
}
