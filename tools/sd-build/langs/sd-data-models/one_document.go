// @note Postgres builds the documents itself, so Go only reads them. The program asks for doc::text, because it wants to show the document as Postgres writes it.
// The same profile stored as rows in four tables and as one JSON document. We count pages and compare a change.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

const people = 20000

// @ Five jobs, two schools and three links for each person.
var parts = []struct {
	name string
	many int
}{{"job", 5}, {"school", 2}, {"link", 3}}

var (
	ctx = context.Background()
	db  *pgx.Conn
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// exec runs a statement and returns the number of rows it changed.
func exec(sql string, args ...any) int64 {
	done, err := db.Exec(ctx, sql, args...)
	must(err)
	return done.RowsAffected()
}

func pages(sql string) int {
	var plans []struct {
		Plan struct {
			Hit  int `json:"Shared Hit Blocks"`
			Read int `json:"Shared Read Blocks"`
		}
	}
	//@ We count the pages that the query touched, as in the last chapter.
	must(db.QueryRow(ctx, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) "+sql).Scan(&plans))
	return plans[0].Plan.Hit + plans[0].Plan.Read
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres"))
	must(err)
	defer db.Close(ctx)

	exec("CREATE TABLE person (id bigint PRIMARY KEY, name text)")
	exec("INSERT INTO person SELECT n, 'person ' || n FROM generate_series(1, $1::int) n", people)
	for _, part := range parts {
		exec("CREATE TABLE " + part.name + " (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, person_id bigint, label text)")
		// written in the order of time, so the rows of one person end up in different pages
		exec(fmt.Sprintf(`INSERT INTO %s (person_id, label) SELECT p, '%s ' || k || ' at company ' || p %% 100
			FROM generate_series(1, $1::int) k, generate_series(1, $2::int) p`, part.name, part.name), part.many, people)
		//@ The foreign keys have an index, so the comparison is fair.
		exec("CREATE INDEX ON " + part.name + " (person_id)")
	}
	exec("CREATE TABLE profile (id bigint PRIMARY KEY, doc jsonb)")
	//@ The same facts, put together into one JSON document for each person.
	exec(`INSERT INTO profile SELECT p.id, jsonb_build_object('name', p.name,
		'jobs',    (SELECT jsonb_agg(label) FROM job    WHERE person_id = p.id),
		'schools', (SELECT jsonb_agg(label) FROM school WHERE person_id = p.id),
		'links',   (SELECT jsonb_agg(label) FROM link   WHERE person_id = p.id)) FROM person p`)
	exec("VACUUM ANALYZE")

	const who = 777
	tables := pages(fmt.Sprintf("SELECT * FROM person WHERE id = %d", who))
	for _, part := range parts {
		tables += pages(fmt.Sprintf("SELECT label FROM %s WHERE person_id = %d", part.name, who))
	}
	fmt.Println("whole profile from 4 tables: ", tables, "pages")
	fmt.Println("whole profile as a document: ", pages(fmt.Sprintf("SELECT doc FROM profile WHERE id = %d", who)), "pages")

	var doc string
	must(db.QueryRow(ctx, "SELECT doc::text FROM profile WHERE id = $1", who).Scan(&doc))
	fmt.Println("the document:", doc[:88], "...")

	exec("CREATE TABLE company (id bigint PRIMARY KEY, name text)")
	exec("INSERT INTO company VALUES (77, 'company 77')")
	//@ With a table of companies the name stands in one row.
	a := exec("UPDATE company SET name = 'Lotus Labs' WHERE id = 77")
	//@ In the documents every copy has to be found and rewritten.
	b := exec(`UPDATE profile SET doc = replace(doc::text, 'company 77"', 'Lotus Labs"')::jsonb
		WHERE doc::text LIKE '%company 77"%'`)
	fmt.Printf("rename one company: %d row in a company table, %d documents when the name is copied into each profile\n", a, b)
}
