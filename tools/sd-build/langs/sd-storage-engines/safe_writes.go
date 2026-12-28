// @note An os.File has no buffer of its own, so every Write goes to the operating system. The method Sync is the fsync of Go.
// @varies The times depend on the disk and on the language, so they differ from run to run. The order and the large gaps stay the same.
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
		//@ Go does not hold anything back here, each write goes to the operating system.
		_, err := file.Write(record) // the operating system has it, the disk perhaps not
		must(err)
		if group > 0 && i%group == 0 {
			//@ Wait until the disk says that it has the data.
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
	//@ One wait for twenty records.
	fmt.Printf("one fsync for 20 records:    %8.1f microseconds for each record\n", writeLog(path, 200, 20))
	fmt.Printf("no fsync, not safe:          %8.1f microseconds for each record\n", writeLog(path, 200, 0))
}
