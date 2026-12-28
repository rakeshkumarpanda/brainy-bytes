// 3.3 Logs, LSM trees and B-trees
// Program "safe_writes" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run safe_writes.go.

// What does a safe write cost? 200 small records: one fsync for each of them, then one fsync for groups of 20.
package main

import (
	"fmt"
	"log"
	"os"
	"path/filepath"
	"time"
)

var record = fmt.Appendf(nil, "%-100s", "transaction 4711 committed")

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// writeLog returns the time for each record in microseconds. A group of 0 means: never wait for the disk.
func writeLog(path string, records, group int) float64 {
	file, err := os.Create(path)
	must(err)
	defer file.Close()
	start := time.Now()
	for i := 1; i <= records; i++ {
		_, err := file.Write(record) // the operating system has it, the disk perhaps not
		must(err)
		if group > 0 && i%group == 0 {
			must(file.Sync())
		}
	}
	return float64(time.Since(start).Nanoseconds()) / 1e3 / float64(records)
}

func main() {
	folder, err := os.MkdirTemp("", "safe")
	must(err)
	path := filepath.Join(folder, "log")
	writeLog(path, 50, 1) // warm up
	fmt.Printf("one fsync for each record:   %8.1f microseconds for each record\n", writeLog(path, 200, 1))
	fmt.Printf("one fsync for 20 records:    %8.1f microseconds for each record\n", writeLog(path, 200, 20))
	fmt.Printf("no fsync, not safe:          %8.1f microseconds for each record\n", writeLog(path, 200, 0))
}
