// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "outbox" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5 github.com/twmb/franz-go/pkg/kadm github.com/twmb/franz-go.
// Run it with go run outbox.go.

// An order must be in the database and an event about it in the log. The shop crashes between the two at order 2.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"slices"
	"strconv"

	"github.com/jackc/pgx/v5"
	"github.com/twmb/franz-go/pkg/kadm"
	"github.com/twmb/franz-go/pkg/kgo"
)

var (
	ctx      = context.Background()
	errCrash = errors.New("the shop crashed")
)

type shop struct {
	db    *pgx.Conn
	kafka *kgo.Client
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect(options ...kgo.Opt) *kgo.Client {
	servers := kgo.SeedBrokers(cmp.Or(os.Getenv("SD_KAFKA"), "localhost:9092"))
	client, err := kgo.NewClient(append(options, servers)...)
	must(err)
	return client
}

func save(tx pgx.Tx, order int) error {
	_, err := tx.Exec(ctx, "INSERT INTO orders VALUES ($1)", order)
	return err
}

func (s *shop) saveAlone(order int) error {
	return pgx.BeginFunc(ctx, s.db, func(tx pgx.Tx) error { return save(tx, order) })
}

func (s *shop) send(topic string, order int) error {
	event := &kgo.Record{Topic: topic, Key: []byte(strconv.Itoa(order)), Value: fmt.Appendf(nil, "order %d placed", order)}
	return s.kafka.ProduceSync(ctx, event).FirstErr()
}

func (s *shop) databaseFirst(order int, crash bool, topic string) error {
	if err := s.saveAlone(order); err != nil {
		return err
	}
	if crash {
		return errCrash
	}
	return s.send(topic, order)
}

func (s *shop) logFirst(order int, crash bool, topic string) error {
	if err := s.send(topic, order); err != nil {
		return err
	}
	if crash {
		return errCrash
	}
	return s.saveAlone(order)
}

func (s *shop) withOutbox(order int, crash bool, _ string) error {
	return pgx.BeginFunc(ctx, s.db, func(tx pgx.Tx) error { // the order and the note about it, together
		if err := save(tx, order); err != nil {
			return err
		}
		if crash {
			return errCrash
		}
		_, err := tx.Exec(ctx, "INSERT INTO outbox (id, key, event) VALUES (gen_random_uuid(), $1, $2)",
			strconv.Itoa(order), fmt.Sprintf("order %d placed", order))
		return err
	})
}

// relay carries the notes from the table to the log, oldest first. Run it again and again.
func (s *shop) relay(topic string) error {
	return pgx.BeginFunc(ctx, s.db, func(tx pgx.Tx) error {
		rows, err := tx.Query(ctx, "SELECT nr, id::text, key, event FROM outbox ORDER BY nr LIMIT 100 FOR UPDATE")
		if err != nil {
			return err
		}
		var numbers []int64
		var records []*kgo.Record
		var nr int64
		var id, key, event string
		_, err = pgx.ForEachRow(rows, []any{&nr, &id, &key, &event}, func() error {
			numbers = append(numbers, nr)
			headers := []kgo.RecordHeader{{Key: "id", Value: []byte(id)}}
			records = append(records, &kgo.Record{Topic: topic, Key: []byte(key), Value: []byte(event), Headers: headers})
			return nil
		})
		if err != nil {
			return err
		}
		if err := s.kafka.ProduceSync(ctx, records...).FirstErr(); err != nil { // first the log has them for certain
			return err
		}
		_, err = tx.Exec(ctx, "DELETE FROM outbox WHERE nr = ANY($1)", numbers)
		return err
	})
}

func events(topic string) (found []int) {
	c := connect(kgo.ConsumePartitions(map[string]map[int32]kgo.Offset{topic: {0: kgo.NewOffset().AtStart()}}))
	defer c.Close()
	for end := false; !end; {
		fetches := c.PollFetches(ctx)
		must(fetches.Err())
		fetches.EachPartition(func(p kgo.FetchTopicPartition) {
			for _, m := range p.Records {
				order, err := strconv.Atoi(string(m.Key))
				must(err)
				found = append(found, order)
				end = m.Offset == p.HighWatermark-1 // the last event of the partition
			}
		})
	}
	return found
}

func minus(all, others []int) []int {
	return slices.DeleteFunc(slices.Clone(all), func(order int) bool { return slices.Contains(others, order) })
}

func main() {
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	s := &shop{db, connect()}
	defer s.kafka.Close()
	admin := kadm.NewClient(s.kafka)

	for _, way := range []struct {
		topic string
		place func(order int, crash bool, topic string) error
	}{{"databaseFirst", s.databaseFirst}, {"logFirst", s.logFirst}, {"withOutbox", s.withOutbox}} {
		_, err := admin.CreateTopic(ctx, 1, 1, nil, way.topic)
		must(err)
		_, err = db.Exec(ctx, `DROP TABLE IF EXISTS orders, outbox;
			CREATE TABLE orders (id int PRIMARY KEY);
			CREATE TABLE outbox (nr bigint GENERATED ALWAYS AS IDENTITY, id uuid, key text, event text)`)
		must(err)
		for order := 1; order <= 3; order++ {
			if err := way.place(order, order == 2, way.topic); !errors.Is(err, errCrash) {
				must(err)
			}
		}
		if way.topic == "withOutbox" {
			must(s.relay(way.topic))
		}
		rows, err := db.Query(ctx, "SELECT id FROM orders ORDER BY id")
		must(err)
		inDB, err := pgx.CollectRows(rows, pgx.RowTo[int])
		must(err)
		inLog := events(way.topic)
		fmt.Printf("%-15s database %v  log %v  without an event: %v  about nothing: %v\n",
			way.topic, inDB, inLog, minus(inDB, inLog), minus(inLog, inDB))
	}
}
