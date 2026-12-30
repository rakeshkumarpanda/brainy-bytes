//@note The rows of pgx know their columns, and a command without columns has only a number of changed rows. BeginFunc commits the transaction, or rolls it back when the function returns an error.
// Row level security on a real Postgres: the database adds the condition on the tenant by itself.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"strconv"
	"strings"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

const all = "SELECT tenant_id, id, sum FROM invoice ORDER BY 1, 2"

const setup = `
	CREATE ROLE rls_owner; CREATE ROLE rls_app; GRANT CREATE ON SCHEMA public TO rls_owner;
	SET ROLE rls_owner;
	//@ The word true means: no error if the setting does not exist. After a transaction it can be an empty text, so NULLIF turns that into NULL.
	CREATE FUNCTION me() RETURNS int STABLE LANGUAGE sql AS $$ SELECT NULLIF(current_setting('app.tenant', true), '')::int $$;
	//@ New rows get the tenant of the request by themselves.
	CREATE TABLE invoice (tenant_id int NOT NULL DEFAULT me(), id int NOT NULL, sum int, PRIMARY KEY (tenant_id, id));
	CREATE TABLE coupon  (code text PRIMARY KEY, tenant_id int NOT NULL DEFAULT me());
	INSERT INTO invoice VALUES (1, 1, 40), (1, 2, 70), (2, 1, 900);
	INSERT INTO coupon VALUES ('SUMMER', 2);
	ALTER TABLE invoice ENABLE ROW LEVEL SECURITY;
	ALTER TABLE coupon  ENABLE ROW LEVEL SECURITY;
	//@ USING for what you see, WITH CHECK for what you write.
	CREATE POLICY own ON invoice USING (tenant_id = me()) WITH CHECK (tenant_id = me());
	CREATE POLICY own ON coupon  USING (tenant_id = me()) WITH CHECK (tenant_id = me());
	GRANT SELECT, INSERT, UPDATE, DELETE ON invoice, coupon TO rls_app;
	RESET ROLE;
`

var (
	ctx   = context.Background()
	admin *pgx.Conn
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func run(sql string) {
	_, err := admin.Exec(ctx, sql)
	must(err)
}

// Answer has the rows of a query, or a text for every other command.
type Answer struct {
	rows [][]any
	text string
}

func (a Answer) String() string {
	if a.text != "" {
		return a.text
	}
	rows := []string{}
	for _, row := range a.rows {
		rows = append(rows, "("+strings.Join(strings.Fields(fmt.Sprintln(row...)), ", ")+")")
	}
	return "[" + strings.Join(rows, ", ") + "]"
}

func ask(role string, tenant int, sql string) (answer Answer) {
	err := pgx.BeginFunc(ctx, admin, func(tx pgx.Tx) error { // one transaction is one request
		//@ The application never works as a superuser and never as the owner.
		if _, err := tx.Exec(ctx, "SET LOCAL ROLE "+role); err != nil {
			return err
		}
		if tenant != 0 {
			//@ The glasses for this one transaction.
			_, err := tx.Exec(ctx, "SELECT set_config('app.tenant', $1, true)", strconv.Itoa(tenant)) // true: only for this transaction
			if err != nil {
				return err
			}
		}
		rows, err := tx.Query(ctx, sql)
		if err != nil {
			return err
		}
		hasColumns := len(rows.FieldDescriptions()) > 0
		answer.rows, err = pgx.CollectRows(rows, func(row pgx.CollectableRow) ([]any, error) { return row.Values() })
		if !hasColumns {
			answer.text = fmt.Sprintf("%d rows changed", rows.CommandTag().RowsAffected())
		}
		return err
	})
	if problem, ok := errors.AsType[*pgconn.PgError](err); ok {
		return Answer{text: "ERROR " + problem.Message}
	}
	must(err)
	return answer
}

func main() {
	var err error
	admin, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	defer admin.Close(ctx)
	run(setup)

	fmt.Println("tenant 1 asks for everything:", ask("rls_app", 1, all))
	fmt.Println("tenant 2 asks for everything:", ask("rls_app", 2, all))
	fmt.Println("no tenant set:               ", ask("rls_app", 0, all))
	fmt.Println("1 changes invoices of 2:     ", ask("rls_app", 1, "UPDATE invoice SET sum = 0 WHERE tenant_id = 2"))
	fmt.Println("1 writes a row for 2:        ", ask("rls_app", 1, "INSERT INTO invoice VALUES (2, 9, 5)"))
	fmt.Println("1 writes without a tenant:   ", ask("rls_app", 1, "INSERT INTO invoice (id, sum) VALUES (3, 5) RETURNING tenant_id, id"))
	fmt.Println("1 takes a coupon name of 2:  ", ask("rls_app", 1, "INSERT INTO coupon (code) VALUES ('SUMMER')"))
	fmt.Println("the owner of the table:      ", len(ask("rls_owner", 1, all).rows), "rows")
	//@ Now the policy also counts for the owner of the table.
	run("ALTER TABLE invoice FORCE ROW LEVEL SECURITY")
	fmt.Println("the owner after FORCE:       ", len(ask("rls_owner", 1, all).rows), "rows")
	fmt.Println("a superuser:                 ", len(ask("postgres", 1, all).rows), "rows")
	run("CREATE VIEW report AS SELECT * FROM invoice; GRANT SELECT ON report TO rls_app")
	fmt.Println("a view made by a superuser:  ", len(ask("rls_app", 1, "SELECT * FROM report").rows), "rows")
	//@ The view uses the rights of the one who asks and not of the one who made it.
	run("ALTER VIEW report SET (security_invoker = true)")
	fmt.Println("the view with the rights of the caller:", len(ask("rls_app", 1, "SELECT * FROM report").rows), "rows")
	run("DROP OWNED BY rls_owner, rls_app CASCADE; DROP ROLE rls_owner, rls_app")
}
