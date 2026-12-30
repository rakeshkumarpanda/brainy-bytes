//@note The other programs of this chapter carry the same helper with them, so that each file runs on its own. The database is reached with pgx and the tools of Postgres are started with os/exec. The deferred Close runs in every case, also after a panic.
// Starts and stops a small family of Postgres 16 servers: one primary and up to two standbys.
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
	//@ Postgres refuses to run as root. If you are root, its commands are handed to the user postgres.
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
	//@ The last one, wal_log_hints, is needed later, for the repair with pg_rewind.
	settings = append(settings, "listen_addresses = '127.0.0.1'", "unix_socket_directories = '/tmp'", "wal_log_hints = on")
	c.Start(name, settings...)
}

func (c *Cluster) Standby(name, source string) {
	// copies all files of the running primary, and -R writes down where to stream from
	from := fmt.Sprintf("host=127.0.0.1 port=%s user=postgres application_name=%s", c.port[source], name)
	//@ The copy is taken while the primary goes on working.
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

type Stock struct {
	Item   string
	Pieces int
}

func stock(db *pgx.Conn) []Stock {
	rows, err := db.Query(ctx, "SELECT item, pieces FROM stock ORDER BY item")
	must(err)
	all, err := pgx.CollectRows(rows, pgx.RowToStructByPos[Stock])
	must(err)
	return all
}

func main() {
	c := NewCluster("delhi", "mumbai")
	defer c.Close()
	c.Primary("delhi")
	delhi := c.Connect("delhi")
	execute(delhi, "CREATE TABLE stock (item text PRIMARY KEY, pieces int)")
	execute(delhi, "INSERT INTO stock VALUES ('rice', 40)")
	//@ From here on, two servers run on your computer.
	c.Standby("mumbai", "delhi")
	mumbai := c.Connect("mumbai")
	fmt.Println("in Mumbai:", stock(mumbai), " came with the copy")

	execute(delhi, "INSERT INTO stock VALUES ('salt', 15)")
	execute(delhi, "UPDATE stock SET pieces = 39 WHERE item = 'rice'")
	lsn := one[string](delhi, "SELECT pg_current_wal_lsn()")
	waitFor(mumbai, lsn)
	fmt.Println("in Mumbai:", stock(mumbai), " came with the log")

	same := one[string](mumbai, "SELECT pg_last_wal_replay_lsn()") == lsn
	fmt.Println("both have reached the same place in the log:", same)
	_, err := mumbai.Exec(ctx, "UPDATE stock SET pieces = 38 WHERE item = 'rice'")
	fmt.Println("a write in Mumbai:", err)
	var name, state, sync string
	//@ A view on the primary with one line for each copy.
	row := delhi.QueryRow(ctx, "SELECT application_name, state, sync_state FROM pg_stat_replication")
	must(row.Scan(&name, &state, &sync))
	fmt.Println("Delhi knows its copies:", name, state, sync)
}
