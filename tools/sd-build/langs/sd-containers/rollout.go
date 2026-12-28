//@note The program starts itself again as a second process for every copy. The customers are a goroutine. The list of the Service is an array of atomic pointers, because the customers read it while the rollout changes it.
// A tiny Deployment and Service: three copies of a real web server are replaced while customers keep asking.
package main

import (
	"cmp"
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"os/exec"
	"strconv"
	"sync/atomic"
	"syscall"
	"time"
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

// serve is the web server. This part runs in a process of its own.
func serve(port, version string, warmUp time.Duration) {
	born := time.Now()
	http.HandleFunc("/", func(w http.ResponseWriter, _ *http.Request) {
		//@ While it warms up, the server answers 503: not now.
		if time.Since(born) < warmUp { // it loads its data first
			w.WriteHeader(http.StatusServiceUnavailable)
		}
		fmt.Fprint(w, version)
	})
	log.Fatal(http.ListenAndServe("127.0.0.1:"+port, nil))
}

var client = http.Client{Timeout: time.Second}

func ask(port int) (status int, text string) {
	response, err := client.Get(fmt.Sprintf("http://127.0.0.1:%d/", port))
	if err != nil {
		return 0, ""
	}
	defer response.Body.Close()
	body, err := io.ReadAll(response.Body)
	if err != nil {
		return 0, ""
	}
	return response.StatusCode, string(body)
}

type pod struct {
	port    int
	process *exec.Cmd
}

var (
	first = must(strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")))
	count int
)

func newPod(version string) *pod {
	port := first + count%8
	count++
	process := exec.Command(must(os.Executable()), strconv.Itoa(port), version, "600ms")
	process.Stderr = os.Stderr
	if err := process.Start(); err != nil {
		log.Fatal(err)
	}
	return &pod{port, process}
}

func (p *pod) ready() bool {
	//@ The readiness probe is an ordinary request, and 200 means ready.
	status, _ := ask(p.port) // the readiness probe
	return status == http.StatusOK
}

func (p *pod) waitReady() {
	for !p.ready() {
		time.Sleep(50 * time.Millisecond)
	}
}

func (p *pod) stop() {
	if err := p.process.Process.Signal(syscall.SIGTERM); err != nil {
		log.Fatal(err)
	}
	p.process.Wait()
}

func rollout(careful bool) (good map[string]int, bad int) {
	pods := []*pod{newPod("v1"), newPod("v1"), newPod("v1")}
	//@ The list is the Service. Customers only ever ask copies on this list.
	var listed [3]atomic.Pointer[pod] // the Service: who may get requests
	for i, p := range pods {
		p.waitReady()
		listed[i].Store(p)
	}
	good = map[string]int{}
	var going atomic.Bool
	going.Store(true)
	done := make(chan struct{})

	go func() { // the customers
		defer close(done)
		for n := 1; going.Load(); n++ {
			//@ The customers go round the list, one copy after another.
			status, text := ask(listed[n%len(listed)].Load().port)
			if status == http.StatusOK {
				good[text]++
			} else {
				bad++
			}
			time.Sleep(10 * time.Millisecond)
		}
	}()

	for i, old := range pods { // one after another
		//@ The new copy starts beside the old one, so for a moment there are four.
		fresh := newPod("v2")
		//@ The only difference between the two passes.
		if careful {
			fresh.waitReady() // only a warm copy is put on the list
		}
		//@ The old copy leaves the list first and is stopped a moment later.
		listed[i].Store(fresh)
		time.Sleep(200 * time.Millisecond) // let running requests finish
		old.stop()
	}
	time.Sleep(300 * time.Millisecond)
	going.Store(false)
	<-done
	for i := range listed {
		listed[i].Load().stop()
	}
	return good, bad
}

func main() {
	if len(os.Args) > 1 {
		serve(os.Args[1], os.Args[2], must(time.ParseDuration(os.Args[3])))
	}
	for _, careful := range []bool{false, true} {
		good, bad := rollout(careful)
		title, failed := "without a readiness probe:", strconv.Itoa(bad)
		if careful {
			title = "with a readiness probe:   "
		}
		switch {
		case bad == 0:
			failed = "none"
		case bad > 20:
			failed = "dozens"
		}
		fmt.Println(title, "served by v1 and by v2:", good["v1"] > 0 && good["v2"] > 0, "  failed requests:", failed)
	}
}
