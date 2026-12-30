//@note The door is an RWMutex. Every sale holds the read lock, and many may hold it at the same time. The move takes the write lock, which it gets only when the last sale has ended, and until it gives the lock back every new sale waits.
// Moving a table to another Postgres server while the shop goes on selling. Logical replication carries the changes.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

//@ A fingerprint over all rows, in the order of the key.
const sum = "SELECT count(*) || ' rows, ' || left(md5(string_agg(id || ':' || rupees, ',' ORDER BY id)), 8) FROM sale"

var (
	ctx   = context.Background()
	bin   = cmp.Or(os.Getenv("SD_PG_BIN"), "/usr/lib/postgresql/16/bin")
	ports = strings.Fields(cmp.Or(os.Getenv("SD_PG_PORTS"), "5522 5523"))
)

// must stops the program with a panic, so that the deferred functions still stop the servers.
func must(err error) {
	if err != nil {
		panic(err)
	}
}

func tool(home, name, where string, args ...string) {
	command := append([]string{bin + "/" + name, "-D", home + "/" + where}, args...)
	if os.Geteuid() == 0 {
		command = append([]string{"runuser", "-u", "postgres", "--"}, command...)
	}
	cmd := exec.Command(command[0], command[1:]...)
	cmd.Dir, cmd.Stderr = "/tmp", os.Stderr
	must(cmd.Run())
}

func link(port string) string {
	return "host=127.0.0.1 port=" + port + " user=postgres dbname=postgres"
}

func connect(port string) *pgx.Conn {
	db, err := pgx.Connect(ctx, link(port))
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

type shop struct {
	door    sync.RWMutex // protects target
	target  string
	sold    atomic.Int64
	over    atomic.Bool
	longest time.Duration
}

// sell works all the time, at the server that counts now.
func (s *shop) sell() {
	for !s.over.Load() {
		start := time.Now()
		//@ Customers do not get an error during the switch. They wait a moment.
		s.door.RLock() // the door is shut only during the switch
		db := connect(s.target)
		execute(db, "INSERT INTO sale (rupees) VALUES (50)")
		if s.sold.Load()%5 == 0 {
			execute(db, "UPDATE sale SET rupees = rupees + 1 WHERE id = 7")
		}
		db.Close(ctx)
		s.door.RUnlock()
		s.sold.Add(1)
		s.longest = max(s.longest, time.Since(start))
	}
}

func move(old, fresh *pgx.Conn) {
	for _, db := range []*pgx.Conn{old, fresh} {
		execute(db, "CREATE TABLE sale (id bigserial PRIMARY KEY, rupees int)")
	}
	execute(old, "INSERT INTO sale (rupees) SELECT 40 FROM generate_series(1, 200000)")
	s := &shop{target: ports[0]}
	var seller sync.WaitGroup
	seller.Go(s.sell)

	//@ The old server is ready to tell others about this table.
	execute(old, "CREATE PUBLICATION move FOR TABLE sale")
	//@ The new server copies the rows and then follows the changes.
	execute(fresh, fmt.Sprintf("CREATE SUBSCRIPTION move CONNECTION '%s' PUBLICATION move", link(ports[0])))
	//@ r stands for ready: the copy is finished and has caught up with the diary.
	for one[string](fresh, "SELECT srsubstate::text FROM pg_subscription_rel") != "r" {
		time.Sleep(50 * time.Millisecond)
	}
	fmt.Println("first copy finished, the shop is selling:", s.sold.Load() > 0)
	time.Sleep(time.Second)

	//@ From here on nobody may write to the old server.
	s.door.Lock() // 1. shut the door, the last sale has ended
	end := one[string](old, "SELECT pg_current_wal_lsn()::text")
	//@ We compare places in the log and do not trust a pause of some seconds.
	for !one[bool](old, fmt.Sprintf("SELECT confirmed_flush_lsn >= '%s' FROM pg_replication_slots", end)) { // 2. the rest arrives
		time.Sleep(10 * time.Millisecond)
	}
	//@ Equal number and equal fingerprint. If not, we open the door again at the old server.
	fmt.Println("old server:", one[string](old, sum)) // 3. compare
	fmt.Println("new server:", one[string](fresh, sum))
	fmt.Println("next number on the new server:", one[int64](fresh, "SELECT last_value FROM sale_id_seq"))
	var refused *pgconn.PgError
	if _, err := fresh.Exec(ctx, "INSERT INTO sale (rupees) VALUES (50)"); errors.As(err, &refused) {
		fmt.Println("a sale on the new server:", refused.Message)
	}
	gap := one[int64](fresh, "SELECT max(id) + 1000 FROM sale")
	//@ The counter that gives out new numbers was never copied.
	execute(fresh, "SELECT setval('sale_id_seq', $1)", gap) // 4. the counter, with some room
	execute(fresh, "DROP SUBSCRIPTION move")
	//@ One value in a setting. All customers go to the new server from now on.
	s.target = ports[1] // 5. the switch
	s.door.Unlock()
	time.Sleep(300 * time.Millisecond)
	s.over.Store(true)
	seller.Wait()
	fmt.Println("the new server sells:", one[bool](fresh, fmt.Sprintf("SELECT count(*) > 0 FROM sale WHERE id > %d", gap)))
	all := one[int64](fresh, "SELECT count(*) FROM sale") == 200_000+s.sold.Load()
	fmt.Printf("every sale is somewhere: %t, longest wait %.1f s\n", all, s.longest.Seconds())
}

func main() {
	home, err := os.MkdirTemp("/tmp", "pg-move-")
	must(err)
	defer os.RemoveAll(home)
	must(os.Chmod(home, 0o777))
	for i, where := range []string{"old", "new"} {
		tool(home, "initdb", where, "-U", "postgres", "-A", "trust")
		settings := fmt.Sprintf("-p %s -k /tmp -c wal_level=logical", ports[i])
		tool(home, "pg_ctl", where, "-w", "-l", home+"/"+where+".log", "-o", settings, "start")
		defer tool(home, "pg_ctl", where, "-m", "immediate", "stop")
	}
	old, fresh := connect(ports[0]), connect(ports[1])
	defer old.Close(ctx)
	defer fresh.Close(ctx)
	move(old, fresh)
}
