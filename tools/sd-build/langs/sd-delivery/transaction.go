//@note The client franz-go has a type for this work, the GroupTransactSession. Its method End puts the new place of the group into the transaction and commits everything together. For the crash the program starts itself again as a second process with one argument.
// Read orders, write invoices, save the place: all in one Kafka transaction. A crash in the middle, and a zombie.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"os/exec"
	"strings"
	"time"

	"github.com/twmb/franz-go/pkg/kadm"
	"github.com/twmb/franz-go/pkg/kerr"
	"github.com/twmb/franz-go/pkg/kgo"
)

var (
	ctx     = context.Background()
	servers = kgo.SeedBrokers(cmp.Or(os.Getenv("SD_KAFKA"), "localhost:9092"))
	//@ The name that survives a restart. It is not the producer id.
	name    = kgo.TransactionalID("invoice-maker")
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func connect(options ...kgo.Opt) *kgo.Client {
	client, err := kgo.NewClient(append(options, servers)...)
	must(err)
	return client
}

func invoice(text string) *kgo.Record {
	return &kgo.Record{Topic: "invoices", Value: []byte(text)}
}

func makeInvoices(crashAfter int) int {
	//@ This session saves a place only inside a transaction and nowhere else.
	s, err := kgo.NewGroupTransactSession(servers, name, kgo.ConsumerGroup("invoice-maker"), kgo.ConsumeTopics("orders"),
		kgo.ConsumeResetOffset(kgo.NewOffset().AtStart()), kgo.SessionTimeout(6*time.Second))
	must(err)
	defer s.Close()
	//@ Ends an open transaction of the same name and shuts out older writers.
	_, _, err = s.Client().ProducerID(ctx) // ends what an earlier writer of this name left open
	must(err)
	for done := 0; ; done++ {
		fetches := s.PollRecords(ctx, 1)
		must(fetches.Err())
		order := fetches.Records()[0]
		//@ From here everything belongs together.
		must(s.Begin())
		//@ ProduceSync waits for the broker, so the invoice is in the log now.
		must(s.ProduceSync(ctx, invoice(strings.Replace(string(order.Value), "order", "invoice", 1))).FirstErr())
		if done == crashAfter {
			//@ The invoice is written, the place is not saved, the program is gone.
			os.Exit(1)
		}
		//@ The new place of the group becomes a part of the transaction, and then everything is committed.
		_, err := s.End(ctx, kgo.TryCommit)
		must(err)
		if order.Offset == fetches[0].Topics[0].Partitions[0].HighWatermark-1 {
			return done + 1 // that was the last order
		}
	}
}

func read(level kgo.IsolationLevel) (rows []string) {
	c := connect(kgo.ConsumePartitions(map[string]map[int32]kgo.Offset{"invoices": {0: kgo.NewOffset().AtStart()}}),
		//@ The reader decides whether it cares.
		kgo.FetchIsolationLevel(level),
		//@ Shows us the markers too. The last entry of the partition is a marker, and so we see the end.
		kgo.KeepControlRecords())
	defer c.Close()
	for end := false; !end; {
		fetches := c.PollFetches(ctx)
		must(fetches.Err())
		fetches.EachPartition(func(p kgo.FetchTopicPartition) {
			for _, m := range p.Records {
				if !m.Attrs.IsControl() {
					rows = append(rows, string(m.Value))
				}
				end = m.Offset == p.HighWatermark-1
			}
		})
	}
	return rows
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "crash" {
		makeInvoices(1)
	}
	p := connect()
	_, err := kadm.NewClient(p).CreateTopics(ctx, 1, 1, nil, "orders", "invoices")
	must(err)
	for n := 1; n <= 3; n++ {
		order := &kgo.Record{Topic: "orders", Value: fmt.Appendf(nil, "order %d", n)}
		must(p.ProduceSync(ctx, order).FirstErr())
	}
	p.Close()

	myself, err := os.Executable()
	must(err)
	maker := exec.Command(myself, "crash")
	maker.Stdout, maker.Stderr = os.Stdout, os.Stderr
	_ = maker.Run() // it ends with an error, because that is what it is for
	fmt.Println("the first maker crashed at order 2")
	fmt.Println("the second maker did", makeInvoices(-1), "orders")
	fmt.Printf("read_uncommitted sees: %q\n", read(kgo.ReadUncommitted()))
	fmt.Printf("read_committed sees:   %q\n", read(kgo.ReadCommitted()))

	old := connect(name)
	defer old.Close()
	must(old.BeginTransaction())
	must(old.ProduceSync(ctx, invoice("invoice from a zombie")).FirstErr())
	//@ A second writer with the same name. From now on the first one is a zombie.
	fresh := connect(name) // the same name: the old one must stop
	defer fresh.Close()
	_, _, err = fresh.ProducerID(ctx)
	must(err)
	err = old.EndTransaction(ctx, kgo.TryCommit)
	var refused *kerr.Error
	if errors.As(err, &refused) {
		fmt.Println("the old writer wants to commit:", refused.Message)
	}
	fmt.Println("read_committed sees:  ", len(read(kgo.ReadCommitted())), "invoices")
}
