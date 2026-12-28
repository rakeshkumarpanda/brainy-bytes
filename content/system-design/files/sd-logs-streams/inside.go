// 5.1 Logs, Kafka and brokers
// Program "inside" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/twmb/franz-go/pkg/kadm github.com/twmb/franz-go.
// Run it with go run inside.go.

// What a partition is on the disk, and what sending in batches is worth.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strconv"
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

// commas writes 1234567 as 1,234,567.
func commas(n int64) string {
	text := strconv.FormatInt(n, 10)
	for i := len(text) - 3; i > 0; i -= 3 {
		text = text[:i] + "," + text[i:]
	}
	return text
}

func main() {
	client := connect()
	defer client.Close()
	admin := kadm.NewClient(client)
	_, err := admin.CreateTopic(ctx, 1, 1, map[string]*string{"segment.bytes": kadm.StringPtr("4194304")}, "views")
	must(err)
	_, err = admin.CreateTopic(ctx, 1, 1, nil, "single")
	must(err)
	event := fmt.Appendf(nil, "%-100s", `{"page": "/product/88", "user": "u-1042", "country": "IN", "ms": 1735123456789}`)

	plain := kgo.ProducerBatchCompression(kgo.NoCompression()) // franz-go would press the batches together
	p := connect(plain, kgo.ProducerLinger(5*time.Millisecond), kgo.MaxBufferedRecords(200_000))
	start := time.Now()
	for range 100_000 {
		p.Produce(ctx, &kgo.Record{Topic: "views", Value: event}, func(_ *kgo.Record, err error) { must(err) })
	}
	must(p.Flush(ctx))
	together := 100_000 / time.Since(start).Seconds()
	p.Close()

	p = connect(plain, kgo.ProducerLinger(0))
	start = time.Now()
	for range 2_000 {
		must(p.ProduceSync(ctx, &kgo.Record{Topic: "single", Value: event}).FirstErr()) // wait for the answer after each single event
	}
	alone := 2_000 / time.Since(start).Seconds()
	p.Close()
	fmt.Printf("one by one %s per second, in batches %s per second\n", commas(int64(alone)), commas(int64(together)))

	configs, err := admin.DescribeBrokerConfigs(ctx, 1)
	must(err)
	folder := ""
	for _, c := range configs[0].Configs {
		if c.Key == "log.dirs" {
			folder = c.MaybeValue()
		}
	}
	files, err := filepath.Glob(folder + "/views-0/*")
	must(err)
	for _, path := range files {
		if ext := filepath.Ext(path); ext == ".log" || ext == ".index" {
			info, err := os.Stat(path)
			must(err)
			fmt.Printf("%-28s %10s bytes\n", info.Name(), commas(info.Size()))
		}
	}
	userHome, err := os.UserHomeDir()
	must(err)
	kafkaHome := cmp.Or(os.Getenv("SD_KAFKA_HOME"), userHome+"/kafka")
	text, err := exec.Command(kafkaHome+"/bin/kafka-dump-log.sh", "--files", folder+"/views-0/00000000000000000000.log").Output()
	must(err)
	batches := regexp.MustCompile(`baseOffset: \d+ lastOffset: \d+ count: \d+`).FindAll(text, 2)
	fmt.Println(string(batches[1]))
}
