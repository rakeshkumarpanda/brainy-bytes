//@note The client franz-go does not say when a partition is at its end, so the program first asks how many events are still in front of the group. It also gets CRC32 as its hash function, because its own choice, murmur2, would put the orders into other partitions than the lesson describes.
// Orders on a real Kafka broker: three partitions, a key, two independent readers, and reading again.
package main

import (
	"cmp"
	"context"
	"fmt"
	"hash/crc32"
	"log"
	"os"
	"slices"
	"strings"

	"github.com/twmb/franz-go/pkg/kadm"
	"github.com/twmb/franz-go/pkg/kgo"
)

var ctx = context.Background()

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

// waiting tells how many events lie behind the saved position of this group.
func waiting(admin *kadm.Client, group string) (count int64) {
	ends, err := admin.ListEndOffsets(ctx, "orders")
	must(err)
	saved, err := admin.FetchOffsetsForTopics(ctx, group, "orders")
	must(err)
	ends.Each(func(end kadm.ListedOffset) {
		place, _ := saved.Lookup("orders", end.Partition)
		count += end.Offset - max(place.At, 0) // -1 means that nothing is saved yet
	})
	return count
}

// readAll reads as a member of this group until every partition is at its end, then saves the positions.
func readAll(admin *kadm.Client, group string) []*kgo.Record {
	var seen []*kgo.Record
	count := waiting(admin, group)
	if count == 0 {
		return seen
	}
	c := connect(
		kgo.ConsumerGroup(group), //@ The place of the reader is stored under this name.
		kgo.ConsumeTopics("orders"),
		kgo.ConsumeResetOffset(kgo.NewOffset().AtStart()), //@ A group without a saved place starts at the oldest event and not at the newest.
		kgo.DisableAutoCommit(),                           //@ We decide ourselves when the place is saved.
	)
	defer c.Close()
	for int64(len(seen)) < count {
		fetches := c.PollFetches(ctx)
		must(fetches.Err())
		seen = append(seen, fetches.Records()...)
	}
	//@ Save the place of this group in the broker.
	must(c.CommitRecords(ctx, seen...))
	slices.SortFunc(seen, func(a, b *kgo.Record) int {
		return cmp.Or(cmp.Compare(a.Partition, b.Partition), cmp.Compare(a.Offset, b.Offset))
	})
	return seen
}

func write(events ...string) {
	byCRC := func(key []byte, partitions int) int { return int(crc32.ChecksumIEEE(key) % uint32(partitions)) }
	p := connect(kgo.RecordPartitioner(kgo.StickyKeyPartitioner(byCRC)))
	defer p.Close()
	var records []*kgo.Record
	for _, event := range events {
		order, what, _ := strings.Cut(event, " ")
		//@ The key decides which partition gets the event.
		records = append(records, &kgo.Record{Topic: "orders", Key: []byte(order), Value: []byte(what)})
	}
	//@ ProduceSync comes back when the broker has answered for all of them.
	must(p.ProduceSync(ctx, records...).FirstErr()) // wait until the broker has everything
}

func main() {
	admin := kadm.NewClient(connect())
	defer admin.Close()
	//@ The topic consists of three logs.
	_, err := admin.CreateTopic(ctx, 3, 1, nil, "orders")
	must(err)
	write("A placed", "B placed", "C placed", "A paid", "B paid", "A sent", "C cancelled", "B sent")

	fmt.Println("partition  offset  key  event")
	for _, m := range readAll(admin, "invoices") {
		fmt.Printf("%9d  %6d  %-3s  %s\n", m.Partition, m.Offset, m.Key, m.Value)
	}

	fmt.Println("invoices reads again:   ", len(readAll(admin, "invoices")), "events")
	fmt.Println("statistics starts late: ", len(readAll(admin, "statistics")), "events")
	write("A returned")
	var more []string
	for _, m := range readAll(admin, "invoices") {
		more = append(more, fmt.Sprintf("(%d, %d, %s, %s)", m.Partition, m.Offset, m.Key, m.Value))
	}
	fmt.Println("invoices, after one more:", more)
}
