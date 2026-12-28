//@note The programs of Postgres are started with os/exec. The settings of a server are lines of text for its file. The deferred functions stop the servers and remove the files in every case, also after a panic.
// A wrong DELETE, an obedient replica, and a journey back in time. Three real Postgres 16 servers.
package main

import (
	"cmp"
	"context"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
)

var (
	ctx   = context.Background()
	bin   = cmp.Or(os.Getenv("SD_PG_BIN"), "/usr/lib/postgresql/16/bin")
	ports = strings.Fields(cmp.Or(os.Getenv("SD_PG_PORTS"), "5522 5523 5524"))
	home  string
)

// must stops the program with a panic, so that the deferred functions still run.
func must(err error) {
	if err != nil {
		panic(err)
	}
}

func tool(name string, args ...string) error {
	command := append([]string{bin + "/" + name}, args...)
	if os.Geteuid() == 0 {
		command = append([]string{"runuser", "-u", "postgres", "--"}, command...)
	}
	cmd := exec.Command(command[0], command[1:]...)
	cmd.Dir = "/tmp"
	if said, err := cmd.CombinedOutput(); err != nil {
		return fmt.Errorf("%s: %w\n%s", name, err, said)
	}
	return nil
}

func start(name, port string, settings ...string) *pgx.Conn {
	settings = append(settings, "port = "+port, "listen_addresses = '127.0.0.1'", "unix_socket_directories = '/tmp'")
	file, err := os.OpenFile(home+"/"+name+"/postgresql.auto.conf", os.O_APPEND|os.O_WRONLY, 0o600)
	must(err)
	_, err = file.WriteString(strings.Join(settings, "\n") + "\n")
	must(err)
	must(file.Close())
	must(tool("pg_ctl", "-D", home+"/"+name, "-w", "-l", home+"/"+name+".log", "start"))
	db, err := pgx.Connect(ctx, "host=127.0.0.1 port="+port+" user=postgres dbname=postgres")
	must(err)
	return db
}

func execute(db *pgx.Conn, sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

// one returns the first value of the first row.
func one[T any](db *pgx.Conn, sql string) T {
	var value T
	must(db.QueryRow(ctx, sql).Scan(&value))
	return value
}

func orders(db *pgx.Conn) int {
	return one[int](db, "SELECT count(*) FROM orders")
}

func add(db *pgx.Conn, n int) {
	execute(db, "INSERT INTO orders (item) SELECT 'tea' FROM generate_series(1, $1::int)", n)
}

func main() {
	var err error
	home, err = os.MkdirTemp("/tmp", "pitr-")
	must(err)
	defer os.RemoveAll(home)
	archive := home + "/archive"
	must(os.Mkdir(archive, 0o777))
	must(os.Chmod(home, 0o777))
	must(os.Chmod(archive, 0o777))
	defer func() {
		for _, name := range []string{"shop", "replica", "nightly"} {
			_ = tool("pg_ctl", "-D", home+"/"+name, "-m", "immediate", "stop") // an error means that it was not running
		}
	}()
	link := "host=127.0.0.1 port=" + ports[0] + " user=postgres"

	must(tool("initdb", "-D", home+"/shop", "-U", "postgres", "-A", "trust"))
	shop := start("shop", ports[0], "archive_mode = on",
		//@ Every finished file of the log is copied into the archive. The command refuses to overwrite a file, as the Postgres manual advises.
		fmt.Sprintf("archive_command = 'test ! -f %s/%%f && cp %%p %s/%%f'", archive, archive))
	defer shop.Close(ctx)
	execute(shop, "CREATE TABLE orders (id serial PRIMARY KEY, item text)")
	add(shop, 1000)
	//@ The base backup, a copy of all files of the running server.
	must(tool("pg_basebackup", "-D", home+"/nightly", "-c", "fast", "-d", link))
	fmt.Println("night:     base backup taken with", orders(shop), "orders")
	//@ The option -R makes the copy a replica that follows the shop.
	must(tool("pg_basebackup", "-D", home+"/replica", "-R", "-c", "fast", "-d", link))
	replica := start("replica", ports[1], "archive_mode = off")
	defer replica.Close(ctx)

	add(shop, 250)
	//@ A moment at which all was well. In real life you find it in the log of the app.
	good := one[string](shop, "SELECT clock_timestamp()::text") // we note the time, as a log of the app would
	time.Sleep(200 * time.Millisecond)
	fmt.Println("day:       the shop has", orders(shop), "orders")
	//@ The mistake. It is a perfectly valid command.
	execute(shop, "DELETE FROM orders") // somebody forgot the WHERE
	time.Sleep(500 * time.Millisecond)
	fmt.Println("accident:  the shop has", orders(shop), "orders, the replica has", orders(replica))

	//@ The current piece of the log is closed early, so that the archive has it.
	wal := one[string](shop, "SELECT pg_walfile_name(pg_switch_wal())")
	for _, err := os.Stat(archive + "/" + wal); err != nil; _, err = os.Stat(archive + "/" + wal) {
		time.Sleep(100 * time.Millisecond)
	}
	//@ With this empty file in its folder a server begins with recovery.
	must(os.WriteFile(home+"/nightly/recovery.signal", nil, 0o644)) // this empty file means: recover first
	back := start("nightly", ports[2], "archive_mode = off",
		//@ How to fetch a piece of the log, at which time to stop, and to open for writing afterwards.
		fmt.Sprintf("restore_command = 'cp %s/%%f %%p'", archive),
		fmt.Sprintf("recovery_target_time = '%s'", good), "recovery_target_action = 'promote'")
	defer back.Close(ctx)
	for one[bool](back, "SELECT pg_is_in_recovery()") {
		time.Sleep(100 * time.Millisecond)
	}
	fmt.Println("restored:  the new server has", orders(back), "orders")
	add(back, 1)
	fmt.Println("and it takes new orders again:", orders(back))
}
