//@note The first part, up to the function waitFor, is the helper of the first program of this chapter. A goroutine looks after the hanging order, and a channel says when it is done. The warning of the server arrives in the function OnNotice of the connection.
// What a commit waits for. A standby that is slow at carrying out, and one that has stopped answering.
package main

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

var ctx = context.Background()

// must stops the program with a panic, so that the deferred Close still stops the servers.
func must(err error) {
	if err != nil {
		panic(err)
	}
}

func env(name, fallback string) string {
	if value := os.Getenv(name); value != "" {
		return value
	}
	return fallback
}

// Cluster starts and stops a small family of Postgres 16 servers: one primary and up to two standbys.
type Cluster struct {
	home string
	port map[string]string
	open []*pgx.Conn
}

func NewCluster(names ...string) *Cluster {
	home, err := os.MkdirTemp("/tmp", "pg-family-")
	must(err)
	must(os.Chmod(home, 0o777))
	ports := strings.Fields(env("SD_PG_PORTS", "5522 5523 5524"))
	c := &Cluster{home: home, port: map[string]string{}}
	for i, name := range names {
		c.port[name] = ports[i]
	}
	return c
}

func (c *Cluster) Run(tool string, args ...string) (string, error) {
	command := append([]string{env("SD_PG_BIN", "/usr/lib/postgresql/16/bin") + "/" + tool}, args...)
	if os.Geteuid() == 0 {
		command = append([]string{"runuser", "-u", "postgres", "--"}, command...)
	}
	cmd := exec.Command(command[0], command[1:]...)
	cmd.Dir = "/tmp"
	said, err := cmd.CombinedOutput()
	if err != nil {
		return "", fmt.Errorf("%s: %w\n%s", tool, err, said)
	}
	return string(said), nil
}

func (c *Cluster) Dir(name string) string {
	return c.home + "/" + name
}

func (c *Cluster) Start(name string, settings ...string) {
	f, err := os.OpenFile(c.Dir(name)+"/postgresql.auto.conf", os.O_APPEND|os.O_WRONLY, 0o600)
	must(err)
	_, err = fmt.Fprintf(f, "port = %s\n%s\n", c.port[name], strings.Join(settings, "\n"))
	must(err)
	must(f.Close())
	_, err = c.Run("pg_ctl", "-D", c.Dir(name), "-w", "-l", c.Dir(name)+".log", "start")
	must(err)
}

func (c *Cluster) Primary(name string, settings ...string) {
	_, err := c.Run("initdb", "-D", c.Dir(name), "-U", "postgres", "-A", "trust")
	must(err)
	settings = append(settings, "listen_addresses = '127.0.0.1'", "unix_socket_directories = '/tmp'", "wal_log_hints = on")
	c.Start(name, settings...)
}

func (c *Cluster) Standby(name, source string) {
	// copies all files of the running primary, and -R writes down where to stream from
	from := fmt.Sprintf("host=127.0.0.1 port=%s user=postgres application_name=%s", c.port[source], name)
	_, err := c.Run("pg_basebackup", "-D", c.Dir(name), "-R", "-X", "stream", "-c", "fast", "-d", from)
	must(err)
	c.Start(name)
}

func (c *Cluster) Stop(name, how string) error {
	_, err := c.Run("pg_ctl", "-D", c.Dir(name), "-m", how, "stop")
	return err
}

func (c *Cluster) Connect(name string) *pgx.Conn {
	config, err := pgx.ParseConfig("host=127.0.0.1 port=" + c.port[name] + " user=postgres dbname=postgres")
	must(err)
	config.OnNotice = func(_ *pgconn.PgConn, notice *pgconn.Notice) {
		fmt.Println("   warning:", notice.Detail)
	}
	db, err := pgx.ConnectConfig(ctx, config)
	must(err)
	c.open = append(c.open, db)
	return db
}

func (c *Cluster) Close() {
	for _, db := range c.open {
		db.Close(ctx)
	}
	for name := range c.port {
		_ = c.Stop(name, "immediate") // an error means that it was not running
	}
	must(os.RemoveAll(c.home))
}

func execute(db *pgx.Conn, sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

// one returns the first value of the first row.
func one[T any](db *pgx.Conn, sql string, args ...any) T {
	var value T
	must(db.QueryRow(ctx, sql, args...).Scan(&value))
	return value
}

// waitFor waits until a standby has carried out the log up to this place.
func waitFor(db *pgx.Conn, lsn string) {
	for !one[bool](db, "SELECT pg_last_wal_replay_lsn() >= $1::pg_lsn", lsn) {
		time.Sleep(10 * time.Millisecond)
	}
}

func main() {
	c := NewCluster("primary", "standby")
	defer c.Close()
	c.Primary("primary")
	c.Standby("standby", "primary")
	db, watcher, standby := c.Connect("primary"), c.Connect("primary"), c.Connect("standby")
	execute(db, "CREATE TABLE orders (id int PRIMARY KEY)")
	//@ Without this name, no commit ever waits for a standby.
	execute(db, "ALTER SYSTEM SET synchronous_standby_names = 'standby'") // from now on, commits wait for it
	execute(db, "SELECT pg_reload_conf()")
	for one[string](watcher, "SELECT sync_state FROM pg_stat_replication") != "sync" {
		time.Sleep(50 * time.Millisecond)
	}

	order := func(n int, level string) {
		execute(db, "SET synchronous_commit = '"+level+"'")
		execute(db, "INSERT INTO orders VALUES ($1)", n)
		here := one[string](watcher, "SELECT pg_current_wal_flush_lsn()")
		//@ How far the standby has written the log to its disk.
		hasLog := one[bool](standby, "SELECT pg_last_wal_receive_lsn() >= $1::pg_lsn", here)
		visible := one[bool](standby, "SELECT count(*) = 1 FROM orders WHERE id = $1", n)
		fmt.Printf("   order %d, %-12s confirmed. In the log of the standby: %t, visible there: %t\n", n, level, hasLog, visible)
	}

	fmt.Println("the standby receives, but is held back in carrying out")
	waitFor(standby, one[string](db, "SELECT pg_current_wal_lsn()"))
	//@ Receiving goes on, carrying out stops.
	execute(standby, "SELECT pg_wal_replay_pause()")
	order(1, "on")
	execute(standby, "SELECT pg_wal_replay_resume()")
	fmt.Println("the standby is healthy again")
	order(2, "remote_apply")

	fmt.Println("the standby is frozen, and the connection still looks open")
	receiver := one[int](standby, "SELECT pid FROM pg_stat_wal_receiver")
	//@ Freezes the process. It neither answers nor closes the connection.
	must(syscall.Kill(receiver, syscall.SIGSTOP))
	order(3, "local")

	session := one[int](db, "SELECT pg_backend_pid()")
	done := make(chan struct{})
	go func() {
		defer close(done)
		time.Sleep(2 * time.Second)
		what := one[string](watcher, "SELECT wait_event FROM pg_stat_activity WHERE pid = $1", session)
		fmt.Println("   order 4 is still waiting after 2 seconds, for", what)
		//@ What an administrator does when a session hangs.
		execute(watcher, "SELECT pg_cancel_backend($1)", session)
	}()
	order(4, "on")
	<-done
	must(syscall.Kill(receiver, syscall.SIGCONT))
}
