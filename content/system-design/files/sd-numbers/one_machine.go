// 1.3 Latency numbers, percentiles and estimation
// Program "one_machine" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run one_machine.go.

// How many small operations per second can one machine do? Two standard tools, one Postgres and one Redis.
// Everything runs on this one computer: the tools and the servers share its processor cores.
package main

import (
	"cmp"
	"fmt"
	"log"
	"math"
	"net/url"
	"os"
	"os/exec"
	"regexp"
	"runtime"
	"strconv"
	"strings"
)

func out(command string, args ...string) string {
	text, err := exec.Command(command, args...).Output()
	if err != nil {
		log.Fatal(command, ": ", err)
	}
	return string(text)
}

func number(text string) float64 {
	n, err := strconv.ParseFloat(text, 64)
	if err != nil {
		log.Fatal(err)
	}
	return n
}

// nice rounds to hundreds, because the last digits are noise, and writes 10000 as 10,000.
func nice(n float64) string {
	whole := int(math.Round(n/100)) * 100
	return fmt.Sprintf("%d,%03d", whole/1000, whole%1000)
}

var (
	tps     = regexp.MustCompile(`tps = ([\d.]+)`)
	latency = regexp.MustCompile(`latency average = ([\d.]+)`)
)

func main() {
	pgbench := cmp.Or(os.Getenv("PGBENCH"), "/usr/lib/postgresql/16/bin/pgbench")
	address, err := url.Parse(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	if err != nil {
		log.Fatal(err)
	}

	fmt.Println("processor cores on this machine:", runtime.NumCPU())
	out(pgbench, "-i", "-q", "-s", "10")
	for _, clients := range []int{1, 8, 32} {
		text := out(pgbench, "-S", "-M", "prepared", "-c", strconv.Itoa(clients), "-j", "2", "-T", "5")
		rate, wait := number(tps.FindStringSubmatch(text)[1]), number(latency.FindStringSubmatch(text)[1])
		fmt.Printf("Postgres, %2d clients %9s indexed reads a second, %.2f ms each\n", clients, nice(rate), wait)
	}
	for _, clients := range []int{1, 50} {
		text := out("redis-benchmark", "-p", address.Port(), "-t", "get", "-n", "200000", "-c", strconv.Itoa(clients), "--csv")
		lines := strings.Split(strings.TrimSpace(text), "\n")
		rate := strings.Trim(strings.Split(lines[len(lines)-1], ",")[1], `"`)
		fmt.Printf("Redis,    %2d clients %9s reads a second\n", clients, nice(number(rate)))
	}
}
