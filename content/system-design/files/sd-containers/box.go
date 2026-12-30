// 7.6 Containers and Kubernetes from zero
// Program "box" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run box.go.

// A container without Docker: one ordinary program, started behind walls that Linux itself offers.
package main

import (
	"fmt"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

// look is the program inside.
func look() {
	var programs []string
	for _, path := range must(filepath.Glob("/proc/[0-9]*/comm")) {
		if name, err := os.ReadFile(path); err == nil { // a program may have ended in the meantime
			programs = append(programs, strings.TrimSpace(string(name)))
		}
	}
	seen := fmt.Sprint(programs)
	if len(programs) > 9 {
		seen = fmt.Sprint(len(programs))
	}
	var cards []string
	for _, card := range must(os.ReadDir("/sys/class/net")) {
		cards = append(cards, card.Name())
	}
	fmt.Println("   my name for this machine:", must(os.Hostname()))
	fmt.Println("   my process number:", os.Getpid(), " programs I can see:", seen)
	fmt.Println("   network cards:", cards)
}

func start(title string, walls ...string) {
	fmt.Println(title)
	command := append(walls, must(os.Executable()), "look")
	said := must(exec.Command(command[0], command[1:]...).Output())
	fmt.Print(strings.ReplaceAll(string(said), must(os.Hostname()), "(the real name)"))
}

func main() {
	if len(os.Args) > 1 {
		look()
		return
	}
	start("without walls")
	inside := `mount -t sysfs none /sys; hostname tea-shop; exec "$@"`
	start("behind walls", "unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net", "sh", "-c", inside, "sh")
	fmt.Println("outside, afterwards")
	fmt.Println("   the name of the machine is unchanged:", must(os.Hostname()) != "tea-shop")
}
