//@note One connection of pgx plays the pool. BeginFunc opens and ends the transaction. The package pgxpool gives back a connection exactly as the last request left it, so it has the same danger, and its hook AfterRelease is the place for a RESET ALL.
// A connection is used by one request after another. What does the second one find there?
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"regexp"
	"strconv"
	"strings"

	"github.com/jackc/pgx/v5"
)

const (
	count   = "SELECT count(*), min(tenant_id) FROM invoice"
	explain = "EXPLAIN (ANALYZE, COSTS OFF, TIMING OFF, SUMMARY OFF, BUFFERS) SELECT sum(sum) FROM invoice"
)

var (
	ctx    = context.Background()
	admin  = connect()
	shared = connect() // the one connection of our small pool
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	conn, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	return conn
}

func run(conn *pgx.Conn, sql string) {
	_, err := conn.Exec(ctx, sql)
	must(err)
}

// asker is a connection or a transaction.
type asker interface {
	QueryRow(ctx context.Context, sql string, args ...any) pgx.Row
}

func rowsSeen(db asker) string {
	var number int
	var tenant *int
	must(db.QueryRow(ctx, count).Scan(&number, &tenant))
	if tenant == nil {
		return fmt.Sprintf("(%d, None)", number)
	}
	return fmt.Sprintf("(%d, %d)", number, *tenant)
}

func careless(tenant int) string {
	if tenant != 0 { // a bug: some path forgets to set it
		//@ The careless way. The next request inherits it.
		run(shared, fmt.Sprintf("SET app.tenant = '%d'", tenant)) // stays until the connection is closed
	}
	return rowsSeen(shared)
}

func setTenant(tx pgx.Tx, tenant int) {
	_, err := tx.Exec(ctx, "SELECT set_config('app.tenant', $1, true)", strconv.Itoa(tenant))
	must(err)
}

func careful(tenant int) (seen string) {
	must(pgx.BeginFunc(ctx, shared, func(tx pgx.Tx) error {
		if tenant != 0 {
			//@ The careful way. The end of the transaction takes it away, also after an error.
			setTenant(tx, tenant)
		}
		seen = rowsSeen(tx)
		return nil // the setting ends with the transaction
	}))
	return seen
}

func plan() string {
	var lines []string
	must(pgx.BeginFunc(ctx, shared, func(tx pgx.Tx) error {
		setTenant(tx, 7)
		rows, err := tx.Query(ctx, explain)
		if err != nil {
			return err
		}
		lines, err = pgx.CollectRows(rows, pgx.RowTo[string])
		return err
	}))
	scan, pages := "", 0
	for _, line := range lines {
		if strings.Contains(line, "Scan") && scan == "" {
			scan = strings.TrimSpace(regexp.MustCompile(` on .*| \(.*|->`).ReplaceAllString(line, ""))
		}
		//@ We count pages and not milliseconds, because pages are the same on every machine.
		if strings.Contains(line, "Buffers") && pages == 0 {
			for _, found := range regexp.MustCompile(`(?:hit|read)=(\d+)`).FindAllStringSubmatch(line, -1) {
				number, err := strconv.Atoi(found[1])
				must(err)
				pages += number
			}
		}
	}
	return fmt.Sprintf("%s %d pages of 8 KB", scan, pages)
}

func main() {
	defer admin.Close(ctx)
	defer shared.Close(ctx)
	run(admin, `
		CREATE ROLE pool_app;
		CREATE TABLE invoice (tenant_id int, id int, sum int);
		INSERT INTO invoice SELECT n % 500 + 1, n, n % 90 FROM generate_series(1, 200000) n;
		ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
		CREATE POLICY own ON invoice USING (tenant_id = NULLIF(current_setting('app.tenant', true), '')::int);
		GRANT SELECT ON invoice TO pool_app;
		ANALYZE invoice;
	`)
	run(shared, "SET ROLE pool_app")
	fmt.Println("careless, request of tenant 7:       ", careless(7))
	fmt.Println("careless, next request forgets it:   ", careless(0), "<- rows of tenant 7")
	run(shared, "RESET app.tenant")
	fmt.Println("careful, request of tenant 7:        ", careful(7))
	fmt.Println("careful, next request forgets it:    ", careful(0))

	fmt.Println("without an index:                    ", plan())
	//@ The tenant comes first, because every query has it.
	run(admin, "CREATE INDEX ON invoice (tenant_id, id)")
	run(admin, "VACUUM ANALYZE invoice")
	fmt.Println("with an index that begins with tenant:", plan())
	run(shared, "RESET ROLE")
	run(admin, "DROP OWNED BY pool_app; DROP ROLE pool_app")
}
