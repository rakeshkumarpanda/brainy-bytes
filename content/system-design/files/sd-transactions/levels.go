// 4.5 Isolation anomalies and distributed transactions
// Program "levels" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run levels.go.

// Five accidents, played at all levels on a real Postgres. Which ones are possible, and what stops the others?
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

const asha = "SELECT money FROM account WHERE name = 'asha'"

var (
	ctx    = context.Background()
	levels = []string{"READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"}
)

type actor struct {
	conn *pgx.Conn
	err  error
}

func newActor() *actor {
	conn, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	if err != nil {
		log.Fatal(err)
	}
	return &actor{conn: conn}
}

func (a *actor) do(sql string, args ...any) {
	if a.err == nil {
		_, a.err = a.conn.Exec(ctx, sql, args...)
	}
}

// number returns the first value of the first row.
func (a *actor) number(sql string) int {
	n := 0
	if a.err == nil {
		a.err = a.conn.QueryRow(ctx, sql).Scan(&n)
	}
	return n
}

func dirtyRead(a, b *actor) bool {
	a.do("UPDATE account SET money = 0 WHERE name = 'asha'")
	seen := b.number(asha)
	a.do("ROLLBACK")
	return seen == 0
}

func secondLook(a, b *actor) bool {
	first := b.number(asha)
	a.do("UPDATE account SET money = 50 WHERE name = 'asha'")
	a.do("COMMIT")
	return b.number(asha) != first
}

func phantom(a, b *actor) bool {
	first := b.number("SELECT count(*) FROM account")
	a.do("INSERT INTO account VALUES ('chen', 10)")
	a.do("COMMIT")
	return b.number("SELECT count(*) FROM account") != first
}

func lostUpdate(a, b *actor) bool {
	x, y := a.number(asha), b.number(asha)
	a.do("UPDATE account SET money = $1 WHERE name = 'asha'", x+10)
	a.do("COMMIT")
	b.do("UPDATE account SET money = $1 WHERE name = 'asha'", y+10)
	b.do("COMMIT")
	return a.number(asha) != 120
}

// writeSkew has a rule: both accounts together never below 0. Each one checks the sum and then takes 150 from its own account.
func writeSkew(a, b *actor) bool {
	const total = "SELECT sum(money) FROM account"
	fineA, fineB := a.number(total) >= 150, b.number(total) >= 150
	if fineA {
		a.do("UPDATE account SET money = money - 150 WHERE name = 'asha'")
	}
	if fineB {
		b.do("UPDATE account SET money = money - 150 WHERE name = 'bilal'")
	}
	a.do("COMMIT")
	b.do("COMMIT")
	return a.number(total) < 0
}

func result(accident func(a, b *actor) bool, level string) string {
	a, b := newActor(), newActor()
	defer a.conn.Close(ctx)
	defer b.conn.Close(ctx)
	for _, c := range []*actor{a, b} {
		c.do("SET SESSION CHARACTERISTICS AS TRANSACTION ISOLATION LEVEL " + level)
		c.do("BEGIN")
	}
	happens := accident(a, b)
	if err := errors.Join(a.err, b.err); err != nil {
		var refused *pgconn.PgError
		if errors.As(err, &refused) && refused.Code == "40001" {
			return "refused"
		}
		log.Fatal(err)
	}
	if happens {
		return "happens"
	}
	return "no"
}

func main() {
	accidents := []func(a, b *actor) bool{dirtyRead, secondLook, phantom, lostUpdate, writeSkew}
	fmt.Printf("%17s%13s%13s%13s%13s%13s\n", "", "dirty_read", "second_look", "phantom", "lost_update", "write_skew")
	setup := newActor()
	defer setup.conn.Close(ctx)
	for _, level := range levels {
		fmt.Printf("%-17s", level)
		for _, accident := range accidents {
			setup.do("DROP TABLE IF EXISTS account")
			setup.do("CREATE TABLE account (name text PRIMARY KEY, money int)")
			setup.do("INSERT INTO account VALUES ('asha', 100), ('bilal', 100)")
			if setup.err != nil {
				log.Fatal(setup.err)
			}
			fmt.Printf("%13s", result(accident, level))
		}
		fmt.Println()
	}
}
