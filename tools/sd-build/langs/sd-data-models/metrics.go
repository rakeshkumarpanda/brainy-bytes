// @note Postgres does all the work here, so Go only sends the statements and prints the answers. The generic function one reads the first value of the answer in the type that the caller names.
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
	//@ The table itself is empty. Its rows live in the pieces that follow.
	exec(`CREATE TABLE point (at timestamptz NOT NULL, sensor integer NOT NULL, celsius real NOT NULL)
		PARTITION BY RANGE (at)`)
	for h := range 24 { // one partition for each hour
		//@ One piece for each hour, 24 in all.
		exec(fmt.Sprintf(`CREATE TABLE point_%02d PARTITION OF point
			FOR VALUES FROM ('2026-12-01 00:00+00'::timestamptz + interval '%d hours')
			TO ('2026-12-01 00:00+00'::timestamptz + interval '%d hours')`, h, h, h+1))
	}
	//@ One point every 10 seconds for each of the 100 sensors.
	exec(`INSERT INTO point SELECT t, s, 20 + s % 10 + extract(hour FROM t AT TIME ZONE 'UTC') / 4
		FROM generate_series('2026-12-01 00:00+00'::timestamptz, '2026-12-01 23:59:50+00', interval '10 seconds') t,
		     generate_series(1, 100) s`)
	exec("VACUUM ANALYZE point")
	rows := one[int]("SELECT count(*) FROM point")
	size := one[int]("SELECT sum(pg_relation_size(inhrelid))::bigint FROM pg_inherits WHERE inhparent = 'point'::regclass")
	fmt.Printf("raw points: %s rows, %.0f MB, %.0f bytes for each point\n",
		thousands(rows), float64(size)/1e6, float64(size)/float64(rows))

	//@ A range of time and one sensor. The planner needs only one of the pieces.
	p := one[[]plan](`EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT avg(celsius) FROM point
		WHERE at >= '2026-12-01 22:00+00' AND at < '2026-12-01 23:00+00' AND sensor = 7`)[0].Plan
	fmt.Printf("one hour of one sensor: %s of %s pages, the other hours are skipped\n", thousands(p.Hit+p.Read), thousands(size/8192))

	//@ The rollup keeps count, lowest, highest and sum, so later averages stay correct.
	exec(`CREATE TABLE per_minute AS SELECT date_trunc('minute', at) AS minute, sensor, count(*) AS n,
		min(celsius) AS low, max(celsius) AS high, sum(celsius) AS total FROM point GROUP BY 1, 2`)
	rows2 := one[int]("SELECT count(*) FROM per_minute")
	size2 := one[int]("SELECT pg_relation_size('per_minute')")
	fmt.Printf("one row per minute: %s rows, %.0f MB\n", thousands(rows2), float64(size2)/1e6)

	a := one[string]("SELECT avg(celsius)::numeric(8,4)::text FROM point WHERE sensor = 7")
	b := one[string]("SELECT (sum(total) / sum(n))::numeric(8,4)::text FROM per_minute WHERE sensor = 7")
	fmt.Printf("average of the day for sensor 7: %s from the raw points, %s from the minutes\n", a, b)

	//@ Throwing away an hour is throwing away a table.
	exec("DROP TABLE point_00") // retention: the oldest hour goes at once
	fmt.Printf("after dropping the first hour: %s rows\n", thousands(one[int]("SELECT count(*) FROM point")))
}
