// 4.2 Time, order and unique ids
// Program "uuids" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run uuids.go.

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
		_, err = db.Exec(ctx, "CREATE EXTENSION IF NOT EXISTS pageinspect")
		must(err)
		pages := size / 8192
		touched := one[int](ctx, db, fmt.Sprintf(`
			WITH leaf AS (SELECT p, (bt_page_stats('%[1]s_pkey', p)).type AS t FROM generate_series(1, %[2]d) p)
			SELECT count(DISTINCT p) FROM leaf, LATERAL bt_page_items('%[1]s_pkey', p) i
			WHERE t = 'l' AND i.htid IN (SELECT ctid FROM %[1]s WHERE n >= %[3]d)`, name, pages-1, rows-1000))
		fmt.Printf("%s   %5.1f MB  %10.0f   %17d of %4d   %18.0f MB\n", name, float64(size)/1e6, rows/float64(pages), touched, pages, written/1e6)
	}
}
