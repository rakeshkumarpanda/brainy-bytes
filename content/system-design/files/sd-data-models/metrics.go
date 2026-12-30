// 3.2 Choosing a data model
// Program "metrics" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run metrics.go.

// One day of measurements of 100 sensors, one point every 10 seconds, in Postgres.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

type plan struct {
	Plan struct {
		Hit  int `json:"Shared Hit Blocks"`
		Read int `json:"Shared Read Blocks"`
	}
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

func exec(sql string) {
	_, err := db.Exec(ctx, sql)
	must(err)
}

func one[T any](sql string) (value T) {
	must(db.QueryRow(ctx, sql).Scan(&value))
	return value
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
	exec("SET max_parallel_workers_per_gather = 0")
	exec(`CREATE TABLE point (at timestamptz NOT NULL, sensor integer NOT NULL, celsius real NOT NULL)
		PARTITION BY RANGE (at)`)
	for h := range 24 { // one partition for each hour
		exec(fmt.Sprintf(`CREATE TABLE point_%02d PARTITION OF point
			FOR VALUES FROM ('2026-12-01 00:00+00'::timestamptz + interval '%d hours')
			TO ('2026-12-01 00:00+00'::timestamptz + interval '%d hours')`, h, h, h+1))
	}
	exec(`INSERT INTO point SELECT t, s, 20 + s % 10 + extract(hour FROM t AT TIME ZONE 'UTC') / 4
		FROM generate_series('2026-12-01 00:00+00'::timestamptz, '2026-12-01 23:59:50+00', interval '10 seconds') t,
		     generate_series(1, 100) s`)
	exec("VACUUM ANALYZE point")
	rows := one[int]("SELECT count(*) FROM point")
	size := one[int]("SELECT sum(pg_relation_size(inhrelid))::bigint FROM pg_inherits WHERE inhparent = 'point'::regclass")
	fmt.Printf("raw points: %s rows, %.0f MB, %.0f bytes for each point\n",
		thousands(rows), float64(size)/1e6, float64(size)/float64(rows))

	p := one[[]plan](`EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT avg(celsius) FROM point
		WHERE at >= '2026-12-01 22:00+00' AND at < '2026-12-01 23:00+00' AND sensor = 7`)[0].Plan
	fmt.Printf("one hour of one sensor: %s of %s pages, the other hours are skipped\n", thousands(p.Hit+p.Read), thousands(size/8192))

	exec(`CREATE TABLE per_minute AS SELECT date_trunc('minute', at) AS minute, sensor, count(*) AS n,
		min(celsius) AS low, max(celsius) AS high, sum(celsius) AS total FROM point GROUP BY 1, 2`)
	rows2 := one[int]("SELECT count(*) FROM per_minute")
	size2 := one[int]("SELECT pg_relation_size('per_minute')")
	fmt.Printf("one row per minute: %s rows, %.0f MB\n", thousands(rows2), float64(size2)/1e6)

	a := one[string]("SELECT avg(celsius)::numeric(8,4)::text FROM point WHERE sensor = 7")
	b := one[string]("SELECT (sum(total) / sum(n))::numeric(8,4)::text FROM per_minute WHERE sensor = 7")
	fmt.Printf("average of the day for sensor 7: %s from the raw points, %s from the minutes\n", a, b)

	exec("DROP TABLE point_00") // retention: the oldest hour goes at once
	fmt.Printf("after dropping the first hour: %s rows\n", thousands(one[int]("SELECT count(*) FROM point")))
}
