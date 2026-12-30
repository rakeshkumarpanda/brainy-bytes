//@note Each run of the job is this same program, started again as a second process. The state is a struct, and encoding/json turns it into the text for the checkpoint. PollRecords can be told to give one event at a time.
//@varies The random numbers of Go are others than those of Python, so the sums are others. The careless job is wrong in the same way, and the safe job is right.
// A stream job on a real Kafka: sums per minute of event time. It is killed twice and must still be right.
package main

import (
	"cmp"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"maps"
	"math"
	"math/rand/v2"
	"os"
	"os/exec"
	"slices"
	"strconv"

	"github.com/jackc/pgx/v5"
	"github.com/twmb/franz-go/pkg/kadm"
	"github.com/twmb/franz-go/pkg/kgo"
)

const (
	partitions = 2
	slack      = 8 // an event may be 8 seconds late in its partition
)

var (
	ctx = context.Background()
	db  *pgx.Conn
)

type sale struct{ At, Rupees int }

type state struct {
	Place map[int32]int64 // partition -> offset of the next event
	Seen  map[int32]int   // partition -> newest second
	Open  map[int]int     // begin of the minute -> rupees
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func execute(sql string, args ...any) {
	_, err := db.Exec(ctx, sql, args...)
	must(err)
}

func connect(options ...kgo.Opt) *kgo.Client {
	servers := kgo.SeedBrokers(cmp.Or(os.Getenv("SD_KAFKA"), "localhost:9092"))
	client, err := kgo.NewClient(append(options, servers)...)
	must(err)
	return client
}

// readFrom gives a function that returns the events of one partition one after another, and nil at the end.
func readFrom(p int32, place, end int64) func() *kgo.Record {
	c := connect(kgo.ConsumePartitions(map[string]map[int32]kgo.Offset{"sales": {p: kgo.NewOffset().At(place)}}))
	return func() *kgo.Record {
		if place == end {
			c.Close()
			return nil
		}
		fetches := c.PollRecords(ctx, 1)
		must(fetches.Err())
		place++
		return fetches.Records()[0]
	}
}

// job reads, adds up, and every 200 events it writes a checkpoint: state, places and results.
func job(safe bool, dieAfter int) {
	s := state{map[int32]int64{}, map[int32]int{}, map[int]int{}}
	//@ Begin with the last checkpoint, or with nothing.
	if err := db.QueryRow(ctx, "SELECT state FROM checkpoint").Scan(&s); !errors.Is(err, pgx.ErrNoRows) {
		must(err)
	}
	client := connect()
	ends, err := kadm.NewClient(client).ListEndOffsets(ctx, "sales")
	must(err)
	client.Close()
	var readers []func() *kgo.Record
	for p := range int32(partitions) {
		//@ The place comes from the checkpoint and not from Kafka.
		readers = append(readers, readFrom(p, s.Place[p], ends["sales"][p].Offset))
	}
	execute("BEGIN")
	for done := 1; len(readers) > 0; {
		//@ So that the run is the same each time.
		next := readers[0] // the partitions take turns
		readers = readers[1:]
		m := next()
		if m == nil {
			continue // this partition has nothing more
		}
		readers = append(readers, next)
		var event sale
		must(json.Unmarshal(m.Value, &event))
		s.Open[event.At-event.At%60] += event.Rupees
		s.Seen[m.Partition] = max(s.Seen[m.Partition], event.At)
		s.Place[m.Partition] = m.Offset + 1
		if len(s.Seen) == partitions {
			//@ The slowest partition, minus 8 seconds.
			closeUntil(&s, slices.Min(slices.Collect(maps.Values(s.Seen)))-slack, safe) // the watermark
		}
		if done == dieAfter {
			os.Exit(1)
		}
		//@ Our barrier: after every 200 events.
		if done%200 == 0 {
			save(s)
		}
		done++
	}
	closeUntil(&s, math.MaxInt, safe)
	save(s)
}

func closeUntil(s *state, mark int, safe bool) {
	for w, rupees := range s.Open {
		if w+60 <= mark {
			//@ It adds to an existing row. A repetition would count twice.
			execute("INSERT INTO result VALUES ($1, $2) ON CONFLICT (minute) DO UPDATE SET rupees = result.rupees + excluded.rupees", w, rupees)
			delete(s.Open, w)
		}
	}
	//@ The careless version commits the results on their own.
	if !safe {
		execute("COMMIT; BEGIN") // results at once, state later: two moments
	}
}

func save(s state) {
	execute("DELETE FROM checkpoint")
	execute("INSERT INTO checkpoint VALUES ($1)", s)
	//@ One commit for all three. This is the whole secret.
	execute("COMMIT; BEGIN") // results, places and state become valid together
}

func writeSales() map[int]int {
	client := connect(kgo.RecordPartitioner(kgo.ManualPartitioner()))
	defer client.Close()
	_, err := kadm.NewClient(client).CreateTopic(ctx, partitions, 1, nil, "sales")
	must(err)
	random, right := rand.New(rand.NewPCG(5, 5)), map[int]int{}
	var records []*kgo.Record
	for n := range 3000 {
		event := sale{max(0, n/5-random.IntN(8)), 1 + random.IntN(99)} // up to 7 seconds out of order
		right[event.At-event.At%60] += event.Rupees
		value, err := json.Marshal(event)
		must(err)
		records = append(records, &kgo.Record{Topic: "sales", Partition: int32(n % partitions), Value: value})
	}
	must(client.ProduceSync(ctx, records...).FirstErr())
	return right
}

func sum(counts map[int]int) (total int) {
	for _, n := range counts {
		total += n
	}
	return total
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	if len(os.Args) == 3 {
		dieAfter, err := strconv.Atoi(os.Args[2])
		must(err)
		job(os.Args[1] == "safe", dieAfter)
		return
	}
	right := writeSales()
	fmt.Println("a batch run over everything:", sum(right), "rupees in", len(right), "minutes")
	myself, err := os.Executable()
	must(err)
	for _, how := range []string{"careless", "safe"} {
		execute("DROP TABLE IF EXISTS checkpoint, result")
		execute("CREATE TABLE checkpoint (state jsonb)")
		execute("CREATE TABLE result (minute int PRIMARY KEY, rupees int)")
		//@ Two crashes, then a run to the end.
		for _, dieAfter := range []int{990, 790, 0} {
			run := exec.Command(myself, how, strconv.Itoa(dieAfter))
			run.Stderr = os.Stderr
			if err := run.Run(); dieAfter == 0 { // the first two end with an error, because they die
				must(err)
			}
		}
		rows, err := db.Query(ctx, "SELECT minute, rupees FROM result")
		must(err)
		got := map[int]int{}
		var minute, rupees int
		_, err = pgx.ForEachRow(rows, []any{&minute, &rupees}, func() error {
			got[minute] = rupees
			return nil
		})
		must(err)
		wrong := []string{}
		for _, m := range slices.Sorted(maps.Keys(right)) {
			if off := got[m] - right[m]; off != 0 {
				wrong = append(wrong, fmt.Sprintf("%d: %+d", m/60, off))
			}
		}
		fmt.Printf("%-9s %d rupees, wrong minutes: %q\n", how, sum(got), wrong)
	}
}
