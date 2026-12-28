//@note The writer is a goroutine. It sends its longest wait through a channel when it is done, and only then the main function reads the map truth. Each small shard has a sync.Mutex.
// Twelve small shards on two databases become twelve small shards on three, while somebody keeps writing.
package main

import (
	"context"
	"fmt"
	"maps"
	"os"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jackc/pgx/v5"
)

//@ The boxes. A row is assigned to a box for ever, and only the box changes its house.
const small = 12 // logical shards. This number never changes.

type page struct{ workspace, id int }

type houses map[string]*pgx.Conn // the databases a, b and c

var ctx = context.Background()

// must stops the program with a panic, so that the deferred functions still drop the databases.
func must(err error) {
	if err != nil {
		panic(err)
	}
}

func execute(db *pgx.Conn, sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

func connect(suffix string) *pgx.Conn {
	dsn := os.Getenv("SD_PG_DSN")
	if dsn == "" {
		dsn = "host=127.0.0.1 user=postgres dbname=postgres"
	}
	config, err := pgx.ParseConfig(dsn)
	must(err)
	config.Database += suffix
	db, err := pgx.ConnectConfig(ctx, config)
	must(err)
	return db
}

func connectAll() houses {
	return houses{"a": connect("_a"), "b": connect("_b"), "c": connect("_c")}
}

func create(db *pgx.Conn, s int) {
	execute(db, fmt.Sprintf("CREATE SCHEMA s%d", s))
	execute(db, fmt.Sprintf("CREATE TABLE s%d.page (workspace int, id int, version int, PRIMARY KEY (workspace, id))", s))
}

func save(db *pgx.Conn, s int, p page, version int, condition string) {
	execute(db, fmt.Sprintf(`INSERT INTO s%d.page VALUES ($1, $2, $3) ON CONFLICT (workspace, id)
		DO UPDATE SET version = excluded.version %s`, s, condition), p.workspace, p.id, version)
}

// newer reads the pages of a small shard that have changed since the version seen.
func newer(db *pgx.Conn, s, seen int) map[page]int {
	//@ Only what is newer than the last round. A real tool reads the changes from the log.
	rows, err := db.Query(ctx, fmt.Sprintf("SELECT workspace, id, version FROM s%d.page WHERE version > $1", s), seen)
	must(err)
	pages := map[page]int{}
	var p page
	var version int
	_, err = pgx.ForEachRow(rows, []any{&p.workspace, &p.id, &version}, func() error {
		pages[p] = version
		return nil
	})
	must(err)
	return pages
}

func main() {
	admin := connect("")
	base := admin.Config().Database
	for _, letter := range []string{"a", "b", "c"} {
		execute(admin, "CREATE DATABASE "+base+"_"+letter)
		defer execute(admin, "DROP DATABASE IF EXISTS "+base+"_"+letter+" WITH (FORCE)")
	}
	db := connectAll()
	//@ The list on the wall.
	var where [small]string // the map: small shard -> database
	for s := range where {
		where[s] = []string{"a", "b"}[s%2]
		create(db[where[s]], s)
	}
	var lock [small]sync.Mutex
	var stop atomic.Bool
	truth := map[page]int{}

	writer := func(done chan<- time.Duration) {
		me := connectAll()
		var slowest time.Duration
		for n := 1; !stop.Load(); n++ {
			p := page{n % 60, n % 7}
			s := p.workspace % small // in real life the hash of the workspace id
			began := time.Now()
			//@ In a real system the router holds back writes for this one shard, or the database takes a lock.
			lock[s].Lock() // stands for the short stop of one small shard
			save(me[where[s]], s, p, n, "")
			truth[p] = n
			lock[s].Unlock()
			slowest = max(slowest, time.Since(began))
		}
		for _, c := range me {
			must(c.Close(ctx))
		}
		done <- slowest
	}

	move := func(s int, to string) {
		old, target := db[where[s]], db[to]
		create(target, s)
		seen := 0
		//@ Three rounds. The first two run while the writer goes on.
		for round := 1; round <= 3; round++ { // copy, copy what changed since then, then the last bit
			if round == 3 {
				lock[s].Lock()
			}
			for p, version := range newer(old, s, seen) {
				//@ Never write something old over something new.
				save(target, s, p, version, "WHERE page.version < excluded.version")
				seen = max(seen, version)
			}
		}
		where[s] = to // one entry in the map changes
		lock[s].Unlock()
		execute(old, fmt.Sprintf("DROP SCHEMA s%d CASCADE", s))
	}

	show := func(title string) {
		all := map[string][]int{"a": nil, "b": nil, "c": nil}
		for s, letter := range where {
			all[letter] = append(all[letter], s)
		}
		fmt.Println(title, all) // Println sorts the keys of a map
	}

	done := make(chan time.Duration)
	go writer(done)
	time.Sleep(500 * time.Millisecond)
	show("before:")
	for _, s := range []int{8, 9, 10, 11} {
		move(s, "c")
	}
	show("after: ")
	time.Sleep(300 * time.Millisecond)
	stop.Store(true)
	slowest := <-done

	found := map[page]int{}
	for s, letter := range where {
		maps.Copy(found, newer(db[letter], s, 0))
	}
	fmt.Println("pages written:", len(truth), " all there with the newest version:", maps.Equal(found, truth))
	fmt.Println("small shards moved: 4 of 12, longest wait of a writer below half a second:", slowest < 500*time.Millisecond)
	for _, c := range db {
		must(c.Close(ctx))
	}
}
