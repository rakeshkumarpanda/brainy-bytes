//@note The first part, up to the function waitFor, is the helper of the first program of this chapter. A map of Go has no order, so the numbers are sorted before they are printed.
// A failover that loses orders, two primaries at the same time, and the repair with pg_rewind.
package main

import (
	"context"
	"fmt"
	"maps"
	"os"
	"os/exec"
	"regexp"
	"slices"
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

func (c *Cluster) Promote(name string) {
	_, err := c.Run("pg_ctl", "-D", c.Dir(name), "-w", "promote")
	must(err)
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

// orders returns the orders of one server, from the number to the thing.
func orders(db *pgx.Conn) map[int]string {
	rows, err := db.Query(ctx, "SELECT id, what FROM orders")
	must(err)
	all := map[int]string{}
	var id int
	var what string
	_, err = pgx.ForEachRow(rows, []any{&id, &what}, func() error {
		all[id] = what
		return nil
	})
	must(err)
	return all
}

func text(orders map[int]string) string {
	var parts []string
	for _, id := range slices.Sorted(maps.Keys(orders)) {
		parts = append(parts, fmt.Sprintf("%d:%s", id, orders[id]))
	}
	return strings.Join(parts, " ")
}

func standby(db *pgx.Conn) bool {
	//@ The question that a driver or a proxy asks: false means that I accept writes.
	return one[bool](db, "SELECT pg_is_in_recovery()")
}

func main() {
	c := NewCluster("east", "west")
	defer c.Close()
	//@ Keep enough old log, so that the repair can find the place where the two went apart.
	c.Primary("east", "wal_keep_size = '256MB'")
	c.Standby("west", "east")
	east, west := c.Connect("east"), c.Connect("west")
	execute(east, "CREATE TABLE orders (id int PRIMARY KEY, what text)")
	execute(east, "INSERT INTO orders VALUES (1, 'tea'), (2, 'rice'), (3, 'salt')")
	waitFor(west, one[string](east, "SELECT pg_current_wal_lsn()"))

	// the line between the two is cut. West stops receiving, and both keep running.
	//@ The standby no longer knows where to listen. For it, the line is cut.
	execute(west, "ALTER SYSTEM SET primary_conninfo = ''")
	execute(west, "SELECT pg_reload_conf()")
	for one[int](west, "SELECT count(*) FROM pg_stat_wal_receiver") > 0 {
		time.Sleep(10 * time.Millisecond)
	}
	execute(east, "INSERT INTO orders VALUES (4, 'lamp')")
	execute(east, "INSERT INTO orders VALUES (5, 'pen')")
	fmt.Println("east has confirmed:   ", text(orders(east)))

	//@ The standby stops following and begins a history of its own, a new timeline.
	c.Promote("west") // the watchman cannot reach east, so west takes over
	execute(west, "INSERT INTO orders VALUES (4, 'soap')")
	execute(west, "INSERT INTO orders VALUES (5, 'milk')")
	execute(east, "INSERT INTO orders VALUES (6, 'cup')") // some customers still reach east
	a, b := orders(east), orders(west)
	fmt.Println("two primaries:   east ", text(a))
	fmt.Println("                 west ", text(b))
	fmt.Println("still a standby? east ", standby(east), " west", standby(west))

	var different, onlyEast []int
	for _, id := range slices.Sorted(maps.Keys(a)) {
		if what, known := b[id]; !known {
			onlyEast = append(onlyEast, id)
		} else if what != a[id] {
			different = append(different, id)
		}
	}
	fmt.Println("one number, two orders:", different, " only in east:", onlyEast)

	// the repair: east has to follow west. The orders that only east knows were saved in a above.
	must(c.Stop("east", "fast"))
	source := "host=127.0.0.1 port=" + c.port["west"] + " user=postgres dbname=postgres"
	//@ Sets the pages of East back to the state of West. The changes that only East had are gone.
	said, err := c.Run("pg_rewind", "-D", c.Dir("east"), "-R", "--source-server", source)
	must(err)
	timeline := regexp.MustCompile(`timeline \d+`).FindString(said)
	last := strings.TrimSpace(said[strings.LastIndex(said, ": ")+2:])
	fmt.Println("pg_rewind:             they diverged on", timeline, "/", last)
	c.Start("east")
	east = c.Connect("east")
	waitFor(east, one[string](west, "SELECT pg_current_wal_lsn()"))
	fmt.Println("after it:        east ", text(orders(east)))
	fmt.Println("still a standby? east ", standby(east))
}
