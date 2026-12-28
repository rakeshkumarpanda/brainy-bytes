//@note Each rider is a goroutine with a connection of its own. All of them wait at the channel start, and closing the channel lets them go together.
// Twenty riders want a car in the same second. Two ways to give out drivers, on a real Postgres.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
)

var (
	ctx = context.Background()
	db  *pgx.Conn
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect() *pgx.Conn {
	con, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	return con
}

// run sends one command and says how many rows it changed.
func run(con *pgx.Conn, sql string, values ...any) int64 {
	done, err := con.Exec(ctx, sql, values...)
	must(err)
	return done.RowsAffected()
}

func lookThenWrite(con *pgx.Conn, rider int) (id int) {
	//@ Look for the nearest free driver.
	must(con.QueryRow(ctx, "SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1").Scan(&id))
	time.Sleep(50 * time.Millisecond) // the app thinks for a moment
	//@ Write some milliseconds later. In between nineteen others have looked as well.
	run(con, "UPDATE driver SET state = 'offered', rider = $1 WHERE id = $2", rider, id)
	return id
}

func claim(con *pgx.Conn, rider int) (id int) {
	//@ Look and write in one statement. A row that another one is holding is skipped.
	must(con.QueryRow(ctx, `
		UPDATE driver SET state = 'offered', rider = $1
		WHERE id = (SELECT id FROM driver WHERE state = 'free' ORDER BY km LIMIT 1 FOR UPDATE SKIP LOCKED)
		RETURNING id`, rider).Scan(&id))
	return id
}

func rush(name string, way func(con *pgx.Conn, rider int) int) {
	run(db, "TRUNCATE driver")
	run(db, "INSERT INTO driver SELECT n, n * 0.1, 'free' FROM generate_series(1, 30) n")
	start, got := make(chan struct{}), make([]int, 20)
	var ready, done sync.WaitGroup
	ready.Add(20)
	for i := range got {
		done.Go(func() {
			con := connect()
			defer con.Close(ctx)
			ready.Done()
			<-start
			got[i] = way(con, i+1)
		})
	}
	ready.Wait()
	close(start)
	done.Wait()

	promises, busiest := map[int]int{}, 0 // driver -> how often he was promised
	for _, id := range got {
		promises[id]++
		busiest = max(busiest, promises[id])
	}
	fmt.Printf("%-16s 20 riders were promised %d different drivers, the busiest got %d promises\n", name, len(promises), busiest)
}

func main() {
	db = connect()
	defer db.Close(ctx)
	run(db, "CREATE TABLE driver (id int PRIMARY KEY, km float8, state text NOT NULL, rider int)")
	rush("lookThenWrite", lookThenWrite)
	rush("claim", claim)
	//@ The state before is part of the condition.
	accept := "UPDATE driver SET state = 'on trip' WHERE id = 1 AND state = 'offered'"
	fmt.Println("driver 1 accepts:", run(db, accept), "row changed. The phone sends it again:", run(db, accept), "rows changed")
}
