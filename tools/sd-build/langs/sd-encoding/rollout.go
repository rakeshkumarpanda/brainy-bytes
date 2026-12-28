//@note In Go the error of the database is a value, and errors.As takes the PgError out of it. The constant trigger holds the commands for the new trigger.
// Renaming a column while an old and a new version of the program are running at the same time.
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

const start = "DROP TABLE IF EXISTS person; CREATE TABLE person (id serial, name text); INSERT INTO person (name) VALUES ('Asha')"

const trigger = `
    CREATE FUNCTION keep_both() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        //@ coalesce takes the first value that is not null. Whichever column is empty gets the value of the other.
        NEW.full_name := coalesce(NEW.full_name, NEW.name);
        NEW.name := coalesce(NEW.name, NEW.full_name);
        RETURN NEW;
    END $$;
    CREATE TRIGGER keep_both BEFORE INSERT ON person FOR EACH ROW EXECUTE FUNCTION keep_both();`

var ctx = context.Background()

type program func(db *pgx.Conn, name string) ([]string, error)

func storeAndList(db *pgx.Conn, insert, list, name string) ([]string, error) {
	if _, err := db.Exec(ctx, insert, name); err != nil {
		return nil, err
	}
	rows, err := db.Query(ctx, list)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowTo[string])
}

//@ Stores a person and returns the list, as the old version does.
func oldProgram(db *pgx.Conn, name string) ([]string, error) { // knows only the column name
	return storeAndList(db, "INSERT INTO person (name) VALUES ($1)", "SELECT name FROM person ORDER BY id", name)
}

func newProgram(db *pgx.Conn, name string) ([]string, error) { // knows only the column full_name
	return storeAndList(db, "INSERT INTO person (full_name) VALUES ($1)", "SELECT full_name FROM person ORDER BY id", name)
}

func attempt(db *pgx.Conn, label string, run program, name string) {
	names, err := run(db, name)
	var refused *pgconn.PgError
	if errors.As(err, &refused) {
		fmt.Printf("  %s: %s\n", label, refused.Message)
		return
	}
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("  %s: %q\n", label, names)
}

func main() {
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres"))
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close(ctx)
	change := func(sql string) {
		if _, err := db.Exec(ctx, sql); err != nil {
			log.Fatal(err)
		}
	}

	fmt.Println("rename in one step")
	change(start)
	//@ One command, one millisecond, and one broken program.
	change("ALTER TABLE person RENAME COLUMN name TO full_name")
	attempt(db, "old program", oldProgram, "Bilal")
	attempt(db, "new program", newProgram, "Chen")

	fmt.Println("expand, copy, contract")
	change(start)
	//@ A new column without a value does not rewrite the table.
	change("ALTER TABLE person ADD COLUMN full_name text") // expand: nobody is disturbed
	change(trigger)
	//@ The rows from before the trigger.
	change("UPDATE person SET full_name = name WHERE full_name IS NULL") // copy the old rows
	attempt(db, "old program", oldProgram, "Bilal")
	attempt(db, "new program", newProgram, "Chen")
	attempt(db, "old program", oldProgram, "Dina")
	//@ The last step, and the only one that cannot be taken back.
	change("DROP TRIGGER keep_both ON person; ALTER TABLE person DROP COLUMN name") // contract: only when
	attempt(db, "new program", newProgram, "Emil")                                  // no old program is left
}
