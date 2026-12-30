//@note Each worker is this same program, started again as a new process with os/exec. The function step is generic, so a result comes back from the journal with its own type. It is an ordinary function and takes the flow as its first argument.
// A small engine for durable execution on Postgres. Workers die, the trip goes on.
package main

import (
	"cmp"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"math"
	"math/rand/v2"
	"os"
	"os/exec"
	"time"

	"github.com/jackc/pgx/v5"
)

var (
	ctx           = context.Background()
	db            *pgx.Conn
	errAsleep     = errors.New("asleep")
	errOtherStory = errors.New("the journal tells another story")
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func execute(sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

// flow puts every result into the journal. A new run reads what is there and does only what is missing.
type flow struct {
	name string
	nr   int
}

//@ The heart of the engine.
func step[T any](f *flow, what string, do func(key string) T) (T, error) {
	f.nr++
	var before, text string
	var result T
	err := db.QueryRow(ctx, "SELECT what, result::text FROM journal WHERE flow = $1 AND nr = $2", f.name, f.nr).Scan(&before, &text)
	if err == nil {
		//@ The journal and the program must tell the same story.
		if before != what {
			return result, fmt.Errorf("%w: step %d was '%s' in the journal, the code says '%s'", errOtherStory, f.nr, before, what)
		}
		err := json.Unmarshal([]byte(text), &result)
		fmt.Printf("  %-12s from the journal: %v\n", what, result)
		return result, err
	}
	if !errors.Is(err, pgx.ErrNoRows) {
		return result, err
	}
	//@ The key is made from the flow and the number of the step, so it is the same in every run.
	result = do(fmt.Sprintf("%s/%d", f.name, f.nr)) // the key for the other company
	if os.Getenv("CRASH_AT") == what {
		fmt.Printf("  %-12s done, and the worker dies\n", what)
		//@ The worst moment: booked, and not noted.
		os.Exit(1)
	}
	data, err := json.Marshal(result)
	must(err)
	execute("INSERT INTO journal VALUES ($1, $2, $3, $4)", f.name, f.nr, what, data)
	fmt.Printf("  %-12s done now: %v\n", what, result)
	return result, nil
}

func (f *flow) sleep(seconds float64) error {
	now := float64(time.Now().UnixMilli()) / 1000
	wake, err := step(f, "timer", func(string) int64 { return int64(math.Round(now + seconds)) })
	if err != nil {
		return err
	}
	if now < float64(wake) {
		//@ No process waits. The trip exists only as rows until the timer rings.
		return errAsleep
	}
	return nil
}

// company is another company. It knows idempotency keys, as every good one does.
func company(what string, rupees int) func(key string) int {
	return func(key string) (price int) {
		//@ The other company recognises the key.
		execute("INSERT INTO booking VALUES ($1, $2, $3) ON CONFLICT DO NOTHING", key, what, rupees)
		must(db.QueryRow(ctx, "SELECT rupees FROM booking WHERE key = $1", key).Scan(&price))
		return price
	}
}

func trip(f *flow, newCode bool) (string, error) {
	//@ A random number must be the same in the replay, so it goes through the journal.
	code, err := step(f, "code", func(string) int { return 1000 + rand.IntN(9000) }) // chance only inside a step
	if err != nil {
		return "", err
	}
	if newCode {
		if _, err := step(f, "insurance", company("insurance", 300)); err != nil {
			return "", err
		}
	}
	flight, err := step(f, "flight", company("flight", 5200))
	if err != nil {
		return "", err
	}
	hotel, err := step(f, "hotel", company("hotel", 3100))
	if err != nil {
		return "", err
	}
	//@ Two seconds here. For the engine there is no difference.
	if err := f.sleep(2); err != nil { // in real life: three days before the trip
		return "", err
	}
	_, err = step(f, "reminder", func(string) string { return fmt.Sprintf("trip %d, %d rupees", code, flight+hotel) })
	return "finished", err
}

func work(how string) {
	result, err := trip(&flow{name: "trip-7"}, how == "new")
	switch {
	case errors.Is(err, errAsleep):
		fmt.Println("  nothing to do until the timer rings, the worker ends")
	case errors.Is(err, errOtherStory):
		fmt.Println("  stopped:", err)
	default:
		must(err)
		fmt.Println("  result:", result)
	}
}

func worker(title, how string, env ...string) {
	fmt.Println(title)
	myself, err := os.Executable()
	must(err)
	//@ Each worker is a new process with an empty memory.
	cmd := exec.Command(myself, how)
	cmd.Env = append(os.Environ(), env...)
	cmd.Stdout, cmd.Stderr = os.Stdout, os.Stderr
	if err := cmd.Run(); len(env) == 0 { // the worker with CRASH_AT ends with an error, because it dies
		must(err)
	}
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	if len(os.Args) > 1 {
		work(os.Args[1])
		return
	}
	execute("CREATE TABLE journal (flow text, nr int, what text, result jsonb, PRIMARY KEY (flow, nr))")
	execute("CREATE TABLE booking (key text PRIMARY KEY, what text, rupees int)")
	worker("worker 1", "old", "CRASH_AT=hotel")
	worker("worker 2", "old")
	time.Sleep(3 * time.Second)
	worker("worker 3, with changed code", "new")
	worker("worker 4", "old")
	rows, err := db.Query(ctx, "SELECT what, rupees FROM booking ORDER BY key")
	must(err)
	type booking struct {
		what   string
		rupees int
	}
	bookings, err := pgx.CollectRows(rows, func(row pgx.CollectableRow) (b booking, err error) {
		return b, row.Scan(&b.what, &b.rupees)
	})
	must(err)
	fmt.Println("bookings:", bookings)
}
