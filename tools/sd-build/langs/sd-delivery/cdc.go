//@note The programs initdb and pg_ctl are started with os/exec. The slot is read with ordinary SQL functions. For reading it as a stream there is the package pglogrepl from the makers of pgx.
// Reading the changes of a real Postgres out of its log, with a logical replication slot.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"strings"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var ctx = context.Background()

// must stops the program with a panic, so that the deferred calls still stop the server.
func must(err error) {
	if err != nil {
		panic(err)
	}
}

func tool(home, name string, args ...string) {
	program := cmp.Or(os.Getenv("SD_PG_BIN"), "/usr/lib/postgresql/16/bin") + "/" + name
	command := append([]string{program, "-D", home + "/data"}, args...)
	if os.Geteuid() == 0 {
		command = append([]string{"runuser", "-u", "postgres", "--"}, command...)
	}
	cmd := exec.Command(command[0], command[1:]...)
	cmd.Dir, cmd.Stderr = "/tmp", os.Stderr
	must(cmd.Run())
}

func connect(port string) *pgx.Conn {
	db, err := pgx.Connect(ctx, "host=127.0.0.1 port="+port+" user=postgres dbname=postgres")
	must(err)
	return db
}

func execute(db *pgx.Conn, sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

// changes reads the slot. peek only looks, get also moves the place of the slot.
//@ peek leaves the bookmark where it is, get moves it.
func changes(db *pgx.Conn, how string) ([]string, error) {
	rows, _ := db.Query(ctx, "SELECT data FROM pg_logical_slot_"+how+"_changes('search', NULL, NULL, 'include-xids', '0')")
	lines, err := pgx.CollectRows(rows, pgx.RowTo[string]) // gives also the error of the query
	var result []string
	for _, line := range lines {
		if line != "BEGIN" && line != "COMMIT" {
			result = append(result, strings.Replace(line, "table public.", "", 1))
		}
	}
	return result, err
}

func count(db *pgx.Conn, how string) int {
	lines, err := changes(db, how)
	must(err)
	return len(lines)
}

// slot returns the megabytes of log that the slot holds back, or null, and its state.
func slot(db *pgx.Conn) (kept, state string) {
	//@ The distance between the end of the log and the oldest part that the slot still needs.
	must(db.QueryRow(ctx, `SELECT coalesce((pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)::bigint / 1000000)::text, 'null'),
		wal_status FROM pg_replication_slots`).Scan(&kept, &state))
	return kept, state
}

func main() {
	home, err := os.MkdirTemp("/tmp", "pg-cdc-")
	must(err)
	defer os.RemoveAll(home)
	must(os.Chmod(home, 0o777))
	port, _, _ := strings.Cut(cmp.Or(os.Getenv("SD_PG_PORTS"), "5522"), " ")
	tool(home, "initdb", "-U", "postgres", "-A", "trust")
	//@ The limit of patience. Without it, the server keeps the log until the disk is full.
	settings := "-p " + port + " -k /tmp -c wal_level=logical -c max_slot_wal_keep_size=64MB"
	tool(home, "pg_ctl", "-w", "-l", home+"/log", "-o", settings, "start")
	defer tool(home, "pg_ctl", "-m", "immediate", "stop")
	db, other := connect(port), connect(port)
	execute(db, "CREATE TABLE product (id int PRIMARY KEY, name text, rupees int)")
	//@ From here on the server remembers where this reader is.
	execute(db, "SELECT pg_create_logical_replication_slot('search', 'test_decoding')")

	execute(other, "BEGIN")
	//@ The insert of tea is written into the log before the one of rice.
	execute(other, "INSERT INTO product VALUES (1, 'tea', 40)") // begins first, commits last
	execute(db, "INSERT INTO product VALUES (2, 'rice', 90)")
	execute(other, "COMMIT")
	execute(db, "UPDATE product SET rupees = 42 WHERE id = 1")
	execute(other, "BEGIN")
	execute(other, "INSERT INTO product VALUES (3, 'gold', 9999)")
	//@ Gold must never appear.
	execute(other, "ROLLBACK") // never happened
	execute(db, "DELETE FROM product WHERE id = 2")
	lines, err := changes(db, "peek")
	must(err)
	fmt.Println(strings.Join(lines, "\n"))

	fmt.Println("crash before the place was saved, so again:", count(db, "peek"), "changes")
	fmt.Println("handled and saved:", count(db, "get"), "changes, then:", count(db, "get"))

	kept, _ := slot(db)
	fmt.Println("log kept for the reader:", kept, "MB")
	for step := range 3 { // the reader is away, the shop is busy
		execute(db, "INSERT INTO product SELECT n, repeat('x', 200), 1 FROM generate_series($1::int, $2::int) n",
			step*100_000+10, step*100_000+100_009)
		//@ At a checkpoint the server tidies up old log files.
		execute(db, "CHECKPOINT")
		kept, state := slot(db)
		fmt.Println("reader is away, kept:", kept, "MB, state:", state)
	}
	//@ Too late.
	_, err = changes(db, "get") // the reader comes back
	var said *pgconn.PgError
	if !errors.As(err, &said) {
		must(err)
		return
	}
	fmt.Printf("Postgres says: %s\nDETAIL:  %s\n", said.Message, said.Detail)
}
