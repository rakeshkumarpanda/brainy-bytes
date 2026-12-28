// 3.5 Replication
// Program "lag" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run lag.go.

// One primary and two standbys. One of them is held back, as if it were busy. We look at what a reader sees.
package main

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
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

type Copy struct {
	name string
	db   *pgx.Conn
}

func page(server *pgx.Conn) []string {
	rows, err := server.Query(ctx, "SELECT words FROM comments ORDER BY id")
	must(err)
	words, err := pgx.CollectRows(rows, pgx.RowTo[string])
	must(err)
	return words
}

// readAfter takes the first copy that has reached this place in the log, else it asks the primary.
func readAfter(lsn string, primary *pgx.Conn, copies ...Copy) (string, []string) {
	for _, c := range copies {
		if one[bool](c.db, "SELECT pg_last_wal_replay_lsn() >= $1::pg_lsn", lsn) {
			return c.name, page(c.db)
		}
	}
	return "primary", page(primary)
}

func main() {
	c := NewCluster("primary", "near", "far")
	defer c.Close()
	c.Primary("primary")
	c.Standby("near", "primary")
	c.Standby("far", "primary")
	primary, near, far := c.Connect("primary"), c.Connect("near"), c.Connect("far")
	execute(primary, "CREATE TABLE comments (id int PRIMARY KEY, name text, words text)")
	start := one[string](primary, "SELECT pg_current_wal_lsn()")
	waitFor(near, start)
	waitFor(far, start)
	execute(far, "SELECT pg_wal_replay_pause()") // still receives the log, does not carry it out

	execute(primary, "INSERT INTO comments VALUES (1, 'Asha', 'Who has the key?')")
	mine := one[string](primary, "SELECT pg_current_wal_lsn()")
	waitFor(near, mine)
	fmt.Println("1. Asha writes, then reloads on far: ", page(far))
	fmt.Println("2. Bilal opens the page on near:     ", page(near))
	fmt.Println("   Bilal reloads, now from far:      ", page(far))

	there := one[string](far, "SELECT pg_last_wal_replay_lsn()")
	behind := one[int](primary, "SELECT pg_wal_lsn_diff($1::pg_lsn, $2::pg_lsn)", mine, there)
	fmt.Println("3. far is behind by some bytes:      ", behind > 0)

	name, words := readAfter(mine, primary, Copy{"far", far})
	fmt.Println("4. with a marker, only far to choose:", name, words)
	name, words = readAfter(mine, primary, Copy{"far", far}, Copy{"near", near})
	fmt.Println("   with a marker, both to choose:    ", name, words)
	execute(far, "SELECT pg_wal_replay_resume()")
	waitFor(far, mine)
	name, words = readAfter(mine, primary, Copy{"far", far})
	fmt.Println("5. far has caught up:                ", name, words)
}
