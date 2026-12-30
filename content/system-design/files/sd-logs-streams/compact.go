// 5.1 Logs, Kafka and brokers
// Program "compact" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/twmb/franz-go/pkg/kadm github.com/twmb/franz-go.
// Run it with go run compact.go.

// A topic that keeps the last value of each key. Prices change, one product is removed.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"strings"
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

func write(p *kgo.Client, key string, value []byte) {
	must(p.ProduceSync(ctx, &kgo.Record{Topic: "prices", Key: []byte(key), Value: value}).FirstErr())
}

func read() (rows []string) {
	c := connect(kgo.ConsumePartitions(map[string]map[int32]kgo.Offset{"prices": {0: kgo.NewOffset().At(0)}}))
	defer c.Close()
	for end := false; !end; {
		fetches := c.PollFetches(ctx)
		must(fetches.Err())
		fetches.EachPartition(func(p kgo.FetchTopicPartition) {
			for _, m := range p.Records {
				value := "gone"
				if m.Value != nil {
					value = string(m.Value)
				}
				rows = append(rows, fmt.Sprintf("%d:%s=%s", m.Offset, m.Key, value))
				end = m.Offset == p.HighWatermark-1 // the last event of the partition
			}
		})
	}
	return rows
}

func main() {
	p := connect()
	defer p.Close()
	config := map[string]*string{ // for a demo only
		"cleanup.policy":            kadm.StringPtr("compact"),
		"segment.ms":                kadm.StringPtr("200"),
		"min.cleanable.dirty.ratio": kadm.StringPtr("0.01"),
	}
	_, err := kadm.NewClient(p).CreateTopic(ctx, 1, 1, config, "prices")
	must(err)

	for _, pair := range []string{"tea 40", "rice 90", "tea 42", "salt 20", "tea 45", "rice 88"} {
		key, value, _ := strings.Cut(pair, " ")
		write(p, key, []byte(value))
	}
	write(p, "salt", nil)
	fmt.Println("before:", strings.Join(read(), " "))
	time.Sleep(500 * time.Millisecond) // let the segment get old enough
	write(p, "milk", []byte("30"))     // a new segment begins, the old one may be cleaned
	for len(read()) > 5 {
		time.Sleep(500 * time.Millisecond)
	}
	fmt.Println("after: ", strings.Join(read(), " "))
	table := map[string]string{}
	for _, row := range read() {
		_, pair, _ := strings.Cut(row, ":")
		key, value, _ := strings.Cut(pair, "=")
		table[key] = value
		if value == "gone" {
			delete(table, key)
		}
	}
	fmt.Println("the current prices:", table)
}
