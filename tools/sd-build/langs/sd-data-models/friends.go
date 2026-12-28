// @note The database does the walking, so the query is the same text in every language. Go only sets the number of hops and reads the plan.
// Friends of friends in Postgres: a table of edges and a query that calls itself.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

const query = `
WITH RECURSIVE reach (person, hops) AS (
    //@ The first round: person 1 with zero hops.
    SELECT 1::bigint, 0
  //@ UNION, and not UNION ALL, removes repeated rows.
  UNION                                     -- UNION drops duplicates, so a pair is followed once
    //@ One hop: the friends of everybody who was found in the round before.
    SELECT k.b, r.hops + 1 FROM reach r JOIN knows k ON k.a = r.person WHERE r.hops < %d
)
SELECT count(DISTINCT person) - 1 FROM reach`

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

func main() {
	ctx := context.Background()
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	//@ The key is an index at the same time. It is sorted by a, so all friends of one person are neighbours.
	_, err = db.Exec(ctx, "CREATE TABLE knows (a bigint, b bigint, PRIMARY KEY (a, b))")
	must(err)
	const people, friends = 100000, 20
	// everybody gets 20 friends, spread over the whole network by a simple formula
	_, err = db.Exec(ctx, `INSERT INTO knows SELECT p, (p * 31 + k * 7919 + p * k) % $1::int + 1
		//@ If the formula produces the same friendship twice, the second one is ignored.
		FROM generate_series(1, $1::int) p, generate_series(1, $2::int) k ON CONFLICT DO NOTHING`, people, friends)
	must(err)
	_, err = db.Exec(ctx, "VACUUM ANALYZE knows")
	must(err)

	for depth := 1; depth <= 4; depth++ {
		walk := fmt.Sprintf(query, depth)
		var plans []struct {
			Plan struct {
				Hit  int `json:"Shared Hit Blocks"`
				Read int `json:"Shared Read Blocks"`
			}
		}
		must(db.QueryRow(ctx, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+walk).Scan(&plans))
		var found int
		must(db.QueryRow(ctx, walk).Scan(&found))
		pages := plans[0].Plan.Hit + plans[0].Plan.Read
		fmt.Printf("up to %d hops: %7s people reached, %9s page reads\n", depth, thousands(found), thousands(pages))
	}
}
