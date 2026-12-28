// @note The struct step contains a slice of steps, so the whole plan becomes a tree. The function walk visits a step and then calls itself for the steps below it.
// The planner chooses by estimates. We give it old statistics, look at its guess, then refresh them.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"strings"

	"github.com/jackc/pgx/v5"
)

type step struct {
	Name    string `json:"Node Type"`
	Table   string `json:"Relation Name"`
	Guessed int    `json:"Plan Rows"`
	Rows    int    `json:"Actual Rows"`
	Loops   int    `json:"Actual Loops"`
	Hit     int    `json:"Shared Hit Blocks"`
	Read    int    `json:"Shared Read Blocks"`
	Plans   []step
}

const query = "SELECT count(c.name) FROM job j JOIN customer c ON c.id = j.customer_id WHERE j.state = 'waiting'"

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

// @ The program walks through the plan, which is a tree of steps.
func walk(s step, depth int) {
	name := strings.Repeat("  ", depth) + s.Name
	if s.Table != "" {
		name += " on " + s.Table
	}
	if depth > 0 {
		fmt.Printf("  %-34s guessed %6s rows, got %6s, pages %7s\n",
			name, thousands(s.Guessed), thousands(s.Rows*s.Loops), thousands(s.Hit+s.Read))
	}
	for _, child := range s.Plans {
		walk(child, depth+1)
	}
}

func main() {
	ctx := context.Background()
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	for _, sql := range []string{
		"SET max_parallel_workers_per_gather = 0",
		"CREATE TABLE customer (id bigint PRIMARY KEY, name text)",
		"INSERT INTO customer SELECT n, 'customer ' || n FROM generate_series(1, 50000) AS n",
		//@ autovacuum_enabled = false also stops the automatic ANALYZE for this table. Never do this on a real system without a reason.
		"CREATE TABLE job (id bigint PRIMARY KEY, customer_id bigint, state text) WITH (autovacuum_enabled = false)",
		"CREATE INDEX job_state ON job (state)",
		"INSERT INTO job SELECT n, n % 50000 + 1, 'done' FROM generate_series(1, 200000) AS n",
		"ANALYZE customer",
		//@ At this moment every job is done, and the statistics say so.
		"ANALYZE job", // statistics: every job is done
		//@ Now 60,000 jobs are waiting, and the statistics do not know it.
		"UPDATE job SET state = 'waiting' WHERE id <= 60000", // then the world changes
	} {
		_, err := db.Exec(ctx, sql)
		must(err)
	}

	for _, label := range []string{"old statistics", "after ANALYZE job"} {
		fmt.Println(label)
		var plans []struct{ Plan step }
		must(db.QueryRow(ctx, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+query).Scan(&plans))
		walk(plans[0].Plan, 0)
		//@ Refresh the statistics after the first round, then ask again.
		_, err := db.Exec(ctx, "ANALYZE job")
		must(err)
	}
}
