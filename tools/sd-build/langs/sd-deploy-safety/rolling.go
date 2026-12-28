//@note The program starts itself again as a second process for every copy. The six customers are goroutines. They share the list of the balancer with the function that changes it, so a mutex protects it.
// Three real copies of a program behind a small balancer. We replace them one by one while customers keep coming.
package main

import (
	"cmp"
	"context"
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"os/exec"
	"os/signal"
	"slices"
	"strconv"
	"sync"
	"syscall"
	"time"
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

// app is the program itself. This part runs in a process of its own.
func app(port, version string) {
	//@ A real program needs time before it can work.
	time.Sleep(400 * time.Millisecond) // start up: load code, fill caches
	mux := http.NewServeMux()
	mux.HandleFunc("/ready", func(w http.ResponseWriter, _ *http.Request) {
		if version == "v3" {
			w.WriteHeader(http.StatusServiceUnavailable) // v3 never becomes ready
		}
	})
	mux.HandleFunc("/", func(w http.ResponseWriter, _ *http.Request) {
		time.Sleep(30 * time.Millisecond)
		fmt.Fprint(w, version)
	})
	server := &http.Server{Addr: "127.0.0.1:" + port, Handler: mux}
	leave, stop := signal.NotifyContext(context.Background(), syscall.SIGTERM)
	defer stop()
	go server.ListenAndServe()
	<-leave.Done()
	//@ The door closes, and Shutdown waits for answers that have begun.
	if err := server.Shutdown(context.Background()); err != nil {
		log.Fatal(err)
	}
}

func start(port int, version string) *exec.Cmd {
	copy := exec.Command(must(os.Executable()), strconv.Itoa(port), version)
	copy.Stderr = os.Stderr
	if err := copy.Start(); err != nil {
		log.Fatal(err)
	}
	return copy
}

type answer struct {
	status int
	who    string
}

var client = http.Client{Timeout: 2 * time.Second}

func ask(port int, path string) answer {
	response, err := client.Get(fmt.Sprintf("http://127.0.0.1:%d%s", port, path))
	if err != nil {
		return answer{0, "nobody"}
	}
	defer response.Body.Close()
	body, err := io.ReadAll(response.Body)
	if err != nil {
		return answer{0, "nobody"}
	}
	return answer{response.StatusCode, string(body)}
}

// ready asks a copy whether it can work.
//@ We ask until the copy says yes, and we have limited patience.
func ready(port int) bool {
	for end := time.Now().Add(2 * time.Second); time.Now().Before(end); time.Sleep(50 * time.Millisecond) {
		if ask(port, "/ready").status == http.StatusOK {
			return true
		}
	}
	return false
}

// balancer knows the copies in use and deals out the customers one after another.
type balancer struct {
	sync.Mutex
	inUse []int
	turn  int
	seen  []answer
}

func (b *balancer) next() int {
	b.Lock()
	defer b.Unlock()
	b.turn++
	return b.inUse[b.turn%len(b.inUse)]
}

func (b *balancer) note(a answer) {
	b.Lock()
	defer b.Unlock()
	b.seen = append(b.seen, a)
}

func (b *balancer) swap(oldPort, newPort int) {
	b.Lock()
	defer b.Unlock()
	//@ First the new copy comes in, then the old one goes out. The number of hands never falls.
	b.inUse = append(b.inUse, newPort)
	b.inUse = slices.DeleteFunc(b.inUse, func(p int) bool { return p == oldPort }) // no new customers for the old copy
}

func rollout(base int, title, version string, careful bool) {
	copies, b := map[int]*exec.Cmd{}, &balancer{}
	for port := base; port < base+3; port++ {
		copies[port] = start(port, "v1")
		b.inUse = append(b.inUse, port)
	}
	for port := range copies {
		if !ready(port) {
			log.Fatal("a first copy did not start on port ", port)
		}
	}
	var people sync.WaitGroup
	stop := make(chan struct{})
	for range 6 {
		people.Go(func() { // a customer
			for {
				select {
				case <-stop:
					return
				default:
					b.note(ask(b.next(), "/"))
				}
			}
		})
	}
	time.Sleep(300 * time.Millisecond)
	result := "finished"
	for oldPort := base; oldPort < base+3; oldPort++ {
		newPort := oldPort + 4
		if !careful {
			//@ No goodbye. Requests that are being answered die with the process.
			copies[oldPort].Process.Kill() // pull the plug
			copies[oldPort].Wait()
			copies[oldPort] = start(oldPort, version) // the balancer knows nothing of all this
			time.Sleep(800 * time.Millisecond)
			continue
		}
		copies[newPort] = start(newPort, version) // one more copy, so that nobody is missing
		if !ready(newPort) {
			result = "stopped, the new copy never became ready"
			break
		}
		b.swap(oldPort, newPort)
		//@ The longest answer takes 0.03 seconds, so 0.2 is plenty.
		time.Sleep(200 * time.Millisecond) // drain: answers that have begun may finish
		if err := copies[oldPort].Process.Signal(syscall.SIGTERM); err != nil {
			log.Fatal(err)
		}
		copies[oldPort].Wait()
		delete(copies, oldPort)
	}
	close(stop)
	people.Wait()
	for _, copy := range copies {
		copy.Process.Kill()
		copy.Wait()
	}
	lost, versions := 0, []string{}
	for _, a := range b.seen {
		if a.status != http.StatusOK {
			lost++
		} else if !slices.Contains(versions, a.who) {
			versions = append(versions, a.who)
		}
	}
	slices.Sort(versions)
	failed := "none"
	if lost > 0 {
		failed = fmt.Sprintf("%.0f%%", 100*float64(lost)/float64(len(b.seen)))
	}
	fmt.Printf("%s: %s\n   answers from %q, failed: %s\n", title, result, versions, failed)
}

func main() {
	if len(os.Args) > 1 {
		app(os.Args[1], os.Args[2])
		return
	}
	base := must(strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")))
	rollout(base, "pull the plug             ", "v2", false)
	rollout(base, "ready first, then drain   ", "v2", true)
	//@ The sick version.
	rollout(base, "a version that is not well", "v3", true)
}
