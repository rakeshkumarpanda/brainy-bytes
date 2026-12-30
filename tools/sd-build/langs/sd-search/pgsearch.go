//@note COPY is the quickest way to load many rows, and pgx offers it as the method CopyFrom. The plan arrives as JSON, and a struct picks out the four numbers and names that we need.
//@varies The random texts of Go are others than those of Python, so the table can be a few pages larger or smaller. The number of pages with the index stays near 62.
// 60,000 product texts in a real Postgres. How many pages of 8 KB must be read to find one word?
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"math/rand/v2"
	"os"
	"strings"

	"github.com/jackc/pgx/v5"
)

type step struct {
	Kind  string  `json:"Node Type"`
	Rows  float64 `json:"Actual Rows"`
	Hit   int     `json:"Shared Hit Blocks"`
	Read  int     `json:"Shared Read Blocks"`
	Plans []step
}

type database struct {
	ctx context.Context
	*pgx.Conn
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func (db database) do(command string) {
	_, err := db.Exec(db.ctx, command)
	must(err)
}

func (db database) explain(title, query string) {
	var text []byte
	must(db.QueryRow(db.ctx, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+query).Scan(&text))
	var plans []struct{ Plan step }
	must(json.Unmarshal(text, &plans))
	plan := plans[0].Plan
	deepest := plan // the step that finds the rows
	for len(deepest.Plans) > 0 {
		deepest = deepest.Plans[0]
	}
	//@ Pages found in memory plus pages asked from the disk.
	pages := plan.Hit + plan.Read
	fmt.Printf("%-28s rows %3.0f   pages read %5d   %s\n", title, plan.Rows, pages, deepest.Kind)
}

func products() [][]any {
	random := rand.New(rand.NewPCG(5, 5))
	first := strings.Fields("lum tor vek san mil dra pon kel bri zug")
	second := strings.Fields("a io en ur ix ola eth und ist ay")
	var rows [][]any
	for i := range 60_000 {
		var words []string
		for range 25 {
			words = append(words, first[random.IntN(10)]+second[random.IntN(10)])
		}
		if i%1000 == 7 {
			//@ Every thousandth product sells teapots, in the plural.
			words = append(words, "teapots") // 60 of them sell teapots
		}
		rows = append(rows, []any{i, strings.Join(words, " ")})
	}
	return rows
}

func main() {
	ctx := context.Background()
	dsn := os.Getenv("SD_PG_DSN")
	if dsn == "" {
		dsn = "dbname=postgres"
	}
	connection, err := pgx.Connect(ctx, dsn)
	must(err)
	defer connection.Close(ctx)
	db := database{ctx, connection}

	db.do("CREATE TABLE product (id int PRIMARY KEY, text text)")
	_, err = db.CopyFrom(ctx, pgx.Identifier{"product"}, []string{"id", "text"}, pgx.CopyFromRows(products()))
	must(err)
	//@ The words are computed by Postgres for each new or changed row. Nobody can forget it.
	db.do("ALTER TABLE product ADD COLUMN words tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED")
	db.do("VACUUM FULL ANALYZE product")

	db.do("SET max_parallel_workers_per_gather = 0")
	//@ A plain search inside the text.
	db.explain("LIKE '%teapot%'", "SELECT id FROM product WHERE text LIKE '%teapot%'")
	match := "SELECT id FROM product WHERE words @@ to_tsquery('english', 'teapot')"
	db.explain("word match, no index", match)
	//@ The inverted index.
	db.do("CREATE INDEX product_words ON product USING gin (words)")
	db.do("ANALYZE product")
	db.explain("word match, inverted index", match)

	var words string
	//@ What the English analyzer makes of a sentence.
	must(db.QueryRow(ctx, "SELECT to_tsvector('english', 'The runners were running past two Teapots')::text").Scan(&words))
	fmt.Println(words)
	var both, phrase bool
	must(db.QueryRow(ctx, `SELECT to_tsvector('english', 'red red red scarf') @@ to_tsquery('english', 'red & teapot'),
	                              to_tsvector('english', 'a red teapot') @@ phraseto_tsquery('english', 'teapot red')`).Scan(&both, &phrase))
	fmt.Println(both, phrase)
}
