// 3.5 Replication
// Program "multi" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run multi.go.

// Two servers that both accept writes, each one a subscriber of the other. The line between them is cut for a while.
package main

import (
	"context"
	"errors"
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

// words returns the text of a note, and "none" if there is no such note.
func words(db *pgx.Conn, n int) string {
	var text string
	err := db.QueryRow(ctx, "SELECT words FROM note WHERE id = $1", n).Scan(&text)
	if errors.Is(err, pgx.ErrNoRows) {
		return "none"
	}
	must(err)
	return text
}

func until(test func() bool) {
	for i := 0; i < 400 && !test(); i++ {
		time.Sleep(50 * time.Millisecond)
	}
}

func main() {
	c := NewCluster("delhi", "london")
	defer c.Close()
	for _, name := range []string{"delhi", "london"} {
		c.Primary(name, "wal_level = logical")
	}
	delhi, london := c.Connect("delhi"), c.Connect("london")
	for _, db := range []*pgx.Conn{delhi, london} {
		execute(db, "CREATE TABLE note (id int PRIMARY KEY, words text)")
		execute(db, "INSERT INTO note VALUES (1, 'draft')")
		execute(db, "CREATE PUBLICATION changes FOR TABLE note")
	}
	subscribe := func(db *pgx.Conn, other string) {
		execute(db, fmt.Sprintf(`CREATE SUBSCRIPTION from_%s
			CONNECTION 'host=127.0.0.1 port=%s user=postgres dbname=postgres'
			PUBLICATION changes WITH (copy_data = false, origin = none)`, other, c.port[other]))
	}
	subscribe(delhi, "london")
	subscribe(london, "delhi")

	execute(delhi, "INSERT INTO note VALUES (2, 'from Delhi')")
	execute(london, "INSERT INTO note VALUES (3, 'from London')")
	until(func() bool { return words(london, 2) != "none" && words(delhi, 3) != "none" })
	fmt.Println("both write, no quarrel:  Delhi has", words(delhi, 3), "/ London has", words(london, 2))

	line := func(state string) {
		execute(delhi, "ALTER SUBSCRIPTION from_london "+state)
		execute(london, "ALTER SUBSCRIPTION from_delhi "+state)
		want := 1
		if state == "DISABLE" {
			want = 0
		}
		for _, db := range []*pgx.Conn{delhi, london} {
			until(func() bool {
				return one[int](db, "SELECT count(*) FROM pg_stat_subscription WHERE pid IS NOT NULL") == want
			})
		}
	}

	line("DISABLE")
	execute(delhi, "UPDATE note SET words = 'Delhi version' WHERE id = 1")
	execute(london, "UPDATE note SET words = 'London version' WHERE id = 1")
	line("ENABLE")
	until(func() bool { return words(delhi, 1) == "London version" && words(london, 1) == "Delhi version" })
	time.Sleep(time.Second)
	fmt.Println("the same note, changed on both sides while the line was cut")
	fmt.Println("   Delhi now says: ", words(delhi, 1))
	fmt.Println("   London now says:", words(london, 1))

	line("DISABLE")
	execute(delhi, "INSERT INTO note VALUES (4, 'four from Delhi')")
	execute(london, "INSERT INTO note VALUES (4, 'four from London')")
	execute(delhi, "INSERT INTO note VALUES (5, 'five from Delhi')")
	execute(delhi, "ALTER SUBSCRIPTION from_london ENABLE")
	execute(london, "ALTER SUBSCRIPTION from_delhi ENABLE")
	failed := func() bool { return one[bool](london, "SELECT apply_error_count > 0 FROM pg_stat_subscription_stats") }
	until(failed)
	fmt.Println("the same new number on both sides")
	fmt.Println("   errors counted in London:", failed())
	fmt.Println("   note 5 arrived in London:", words(london, 5))
}
