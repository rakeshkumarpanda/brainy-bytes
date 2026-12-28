//@note The client franz-go talks to the group in the background, so the program asks the broker who has which partitions. For the crash the program starts itself again as a second process with one argument.
// One group of consumers on four partitions: who reads what, and what a crash repeats.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"math"
	"os"
	"os/exec"
	"slices"
	"time"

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

func member() *kgo.Client {
	return connect(kgo.ConsumerGroup("invoices"), kgo.ConsumeTopics("orders"), kgo.DisableAutoCommit(),
		kgo.ConsumeResetOffset(kgo.NewOffset().AtStart()),
		kgo.SessionTimeout(6*time.Second)) //@ If the broker hears nothing for 6 seconds, the member counts as dead. The usual value is 45 seconds.
}

func take(c *kgo.Client, count int) (got []*kgo.Record) {
	for len(got) < count {
		fetches := c.PollRecords(ctx, count-len(got))
		must(fetches.Err())
		got = append(got, fetches.Records()...)
	}
	return got
}

func texts(records []*kgo.Record) (result []string) {
	for _, r := range records {
		result = append(result, string(r.Value))
	}
	return result
}

// crash runs in a process of its own.
func crash() {
	c := member()
	first := take(c, 3)
	fmt.Printf("worker 1 handles %q\n", texts(first))
	//@ The saved place is behind the second event, so it says: next is event 3.
	must(c.CommitRecords(ctx, first[1]))
	//@ The process ends at once and leaves the group without a word.
	os.Exit(1) // power failure: no goodbye to the broker
}

// partitionsOfEach asks the broker how many partitions each member of the group has.
func partitionsOfEach(admin *kadm.Client) (sizes []int) {
	groups, err := admin.DescribeGroups(ctx, "invoices")
	must(err)
	for _, m := range groups["invoices"].Members {
		count := 0
		if plan, ok := m.Assigned.AsConsumer(); ok && len(plan.Topics) > 0 {
			count = len(plan.Topics[0].Partitions)
		}
		sizes = append(sizes, count)
	}
	slices.SortFunc(sizes, func(a, b int) int { return b - a })
	return sizes
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "crash" {
		crash()
	}
	client := connect(kgo.RecordPartitioner(kgo.ManualPartitioner()))
	defer client.Close()
	admin := kadm.NewClient(client)
	_, err := admin.CreateTopic(ctx, 4, 1, nil, "orders")
	must(err)

	var team []*kgo.Client
	for _, size := range []int{1, 2, 4, 5} {
		for len(team) < size {
			team = append(team, member())
		}
		want := make([]int, size)
		for p := range 4 {
			want[p%size]++
		}
		//@ Every member asks regularly in the background. The assignment arrives while it asks.
		for !slices.Equal(partitionsOfEach(admin), want) {
			time.Sleep(50 * time.Millisecond)
		}
		fmt.Printf("%d in the group, partitions for each: %v\n", size, partitionsOfEach(admin))
	}
	for _, c := range team {
		c.Close()
	}

	for n := 1; n < 7; n++ {
		event := &kgo.Record{Topic: "orders", Partition: 0, Value: fmt.Appendf(nil, "event %d", n)}
		client.Produce(ctx, event, func(_ *kgo.Record, err error) { must(err) })
	}
	must(client.Flush(ctx))
	myself, err := os.Executable()
	must(err)
	//@ The crash happens in a second process.
	worker := exec.Command(myself, "crash")
	worker.Stdout, worker.Stderr = os.Stdout, os.Stderr
	_ = worker.Run() // it ends with an error, because that is what it is for
	start := time.Now()
	c := member()
	defer c.Close()
	//@ The next worker gets the partition after the timeout.
	fmt.Printf("worker 2 handles %q\n", texts(take(c, 4)))
	fmt.Printf("worker 2 had to wait about %.0f seconds\n", math.Round(time.Since(start).Seconds()/3)*3)
}
