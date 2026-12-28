//@note pgx reaches the two databases, and the tools of Postgres are started with os/exec. Every helper opens a connection for its commands and closes it again, as separate programs would do. The function must uses panic, so the deferred cleaning still runs.
// A transfer between two real Postgres servers, and a coordinator that dies at the worst moment.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strings"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	ctx   = context.Background()
	banks = []string{"delhi", "london"}
	port  = map[string]string{}
	home  string
)

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func dir(bank string) string { return filepath.Join(home, bank) }

func tool(name string, args ...string) error {
	command := append([]string{cmp.Or(os.Getenv("SD_PG_BIN"), "/usr/lib/postgresql/16/bin") + "/" + name}, args...)
	if os.Geteuid() == 0 { // Postgres refuses to run as root
		command = append([]string{"runuser", "-u", "postgres", "--"}, command...)
	}
	cmd := exec.Command(command[0], command[1:]...)
	cmd.Dir = "/tmp"
	return cmd.Run()
}

func connect(bank string) *pgx.Conn {
	c, err := pgx.Connect(ctx, "host=127.0.0.1 user=postgres dbname=postgres port="+port[bank])
	must(err)
	return c
}

// run sends the commands over one connection and stops at the first error.
func run(bank string, commands ...string) error {
	c := connect(bank)
	defer c.Close(ctx)
	for _, sql := range commands {
		if _, err := c.Exec(ctx, sql); err != nil {
			return err
		}
	}
	return nil
}

func money(bank string) (amount int) {
	c := connect(bank)
	defer c.Close(ctx)
	must(c.QueryRow(ctx, "SELECT money FROM account").Scan(&amount))
	return amount
}

func prepared(bank string) []string {
	c := connect(bank)
	defer c.Close(ctx)
	//@ All transactions that have said yes and wait for the decision.
	rows, err := c.Query(ctx, "SELECT gid FROM pg_prepared_xacts")
	must(err)
	names, err := pgx.CollectRows(rows, pgx.RowTo[string])
	must(err)
	return names
}

func show(text string) {
	delhi, london := money("delhi"), money("london")
	fmt.Printf("%s\n   money {delhi: %d, london: %d}, sum %d, prepared {delhi: %v, london: %v}\n",
		text, delhi, london, delhi+london, prepared("delhi"), prepared("london"))
}

// vote is phase 1. Do the work and promise. After this, the bank can no longer say no.
func vote(bank string, change int, name string) error {
	//@ The last command is the yes. It is on the disk now, and the session is free.
	return run(bank, "BEGIN", fmt.Sprintf("UPDATE account SET money = money + %d", change), "PREPARE TRANSACTION '"+name+"'")
}

func start(bank string) {
	must(tool("initdb", "-D", dir(bank), "-U", "postgres", "-A", "trust"))
	f, err := os.OpenFile(dir(bank)+"/postgresql.auto.conf", os.O_APPEND|os.O_WRONLY, 0o600)
	must(err)
	//@ The normal value of max_prepared_transactions is 0, which means that this feature is off.
	_, err = fmt.Fprintf(f, "port = %s\nunix_socket_directories = '/tmp'\nmax_prepared_transactions = 10\n", port[bank])
	must(err)
	must(f.Close())
	must(tool("pg_ctl", "-D", dir(bank), "-w", "-l", dir(bank)+".log", "start"))
	must(run(bank, "CREATE TABLE account (money int CHECK (money >= 0))", "INSERT INTO account VALUES (100)"))
}

// clean stops both servers and removes their files.
func clean() {
	for _, bank := range banks {
		tool("pg_ctl", "-D", dir(bank), "-m", "immediate", "stop") // an error only says that this server was not running
	}
	os.RemoveAll(home)
}

func main() {
	for i, p := range strings.Fields(cmp.Or(os.Getenv("SD_PG_PORTS"), "5522 5523"))[:2] {
		port[banks[i]] = p
	}
	var err error
	home, err = os.MkdirTemp("/tmp", "pg-two-")
	must(err)
	must(os.Chmod(home, 0o777))
	defer clean()
	for _, bank := range banks {
		start(bank)
	}
	show("at the beginning")

	must(vote("delhi", -30, "t1"))
	must(vote("london", 30, "t1"))
	show("both have promised, nothing is visible yet")
	for _, bank := range banks {
		must(run(bank, "COMMIT PREPARED 't1'"))
	}
	show("both have carried it out")

	var no *pgconn.PgError
	must(vote("london", 500, "t2"))
	err = vote("delhi", -500, "t2")
	if errors.As(err, &no) && no.Code == "23514" { // the number of a broken CHECK rule
		fmt.Println("Delhi votes no, there is not enough money")
		must(run("london", "ROLLBACK PREPARED 't2'"))
	} else {
		must(err)
	}
	show("so London takes it back")

	var decided []string // the log of the coordinator, on a disk in real life
	must(vote("delhi", -20, "t3"))
	must(vote("london", 20, "t3"))
	//@ The one line that counts. Whatever is not in the log was never decided.
	decided = append(decided, "t3") // the moment of the decision
	must(run("delhi", "COMMIT PREPARED 't3'"))
	show("the coordinator dies after telling only Delhi")

	//@ Do not wait for the lock for ever, only for 300 ms.
	err = run("london", "SET lock_timeout = 300", "UPDATE account SET money = money + 1")
	if errors.As(err, &no) && no.Code == "55P03" { // the number of a lock that was not free in time
		fmt.Println("another customer in London:", no.Message)
	} else {
		must(err)
	}
	must(tool("pg_ctl", "-D", dir("london"), "-w", "-m", "immediate", "-l", dir("london")+".log", "restart"))
	show("London crashes and starts again, and its promise is still there")

	for _, bank := range banks { // a new coordinator reads the log
		for _, name := range prepared(bank) {
			//@ Found in the log: commit. Not found: take it back.
			end := "ROLLBACK"
			if slices.Contains(decided, name) {
				end = "COMMIT"
			}
			must(run(bank, end+" PREPARED '"+name+"'"))
		}
	}
	show("a new coordinator reads the log and finishes")
}
