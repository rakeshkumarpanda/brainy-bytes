//@note The program inside is this same program, started again with the word look. The walls come from the command unshare, as in Python. Go could also ask the kernel for them directly, with SysProcAttr of os/exec, and Docker itself is written in Go.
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
//@ It only asks and prints.
func look() {
	var programs []string
	//@ In Linux every process has a folder in /proc, so this lists all that can be seen.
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
	//@ We hide the real name of the build machine in the output.
	fmt.Print(strings.ReplaceAll(string(said), must(os.Hostname()), "(the real name)"))
}

func main() {
	if len(os.Args) > 1 {
		look()
		return
	}
	start("without walls")
	//@ Inside we show the new network, give the box a name and then become the real program.
	inside := `mount -t sysfs none /sys; hostname tea-shop; exec "$@"`
	//@ New namespaces for the name, the process numbers, the files and the network.
	start("behind walls", "unshare", "--uts", "--pid", "--fork", "--mount", "--mount-proc", "--net", "sh", "-c", inside, "sh")
	fmt.Println("outside, afterwards")
	//@ Outside, nothing has been renamed.
	fmt.Println("   the name of the machine is unchanged:", must(os.Hostname()) != "tea-shop")
}
