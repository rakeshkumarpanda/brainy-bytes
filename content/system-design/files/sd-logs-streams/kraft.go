// 5.1 Logs, Kafka and brokers
// Program "kraft" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/twmb/franz-go/pkg/kadm github.com/twmb/franz-go.
// Run it with go run kraft.go.

// Three servers that are brokers and controllers at once. The active controller dies, then a second one.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"time"

	"github.com/twmb/franz-go/pkg/kadm"
	"github.com/twmb/franz-go/pkg/kerr"
	"github.com/twmb/franz-go/pkg/kgo"
)

func must(err error) {
	if err != nil {
		panic(err) // panic and not log.Fatal, so that the servers are still stopped
	}
}

type family struct {
	dir     string
	address string
	running map[int]*exec.Cmd
}

type server struct {
	n    int
	role string //@ A server can be a broker, a controller or both.
}

func script(name, logs string, args ...string) *exec.Cmd {
	home, err := os.UserHomeDir()
	must(err)
	cmd := exec.Command(filepath.Join(cmp.Or(os.Getenv("SD_KAFKA_HOME"), home+"/kafka"), "bin", name), args...)
	cmd.Env = append(os.Environ(), "KAFKA_HEAP_OPTS=-Xmx384m -Xms128m", "LOG_DIR="+logs)
	return cmd
}

func newFamily(servers ...server) *family {
	ports := strings.Fields(cmp.Or(os.Getenv("SD_KAFKA_PORTS"), "9192 9193 9194 9195 9196 9197"))
	dir, err := os.MkdirTemp("", "kafka-family-")
	must(err)
	f := &family{dir: dir, running: map[int]*exec.Cmd{}}
	shift := 0
	if len(servers) < 4 {
		shift = 3
	}
	var brokers, voters []string
	for i, s := range servers {
		if strings.Contains(s.role, "broker") {
			brokers = append(brokers, "127.0.0.1:"+ports[i])
		}
		if strings.Contains(s.role, "controller") {
			voters = append(voters, fmt.Sprintf("%d@127.0.0.1:%s", s.n, ports[i+shift]))
		}
	}
	f.address = strings.Join(brokers, ",")
	for i, s := range servers {
		var listeners []string
		if strings.Contains(s.role, "broker") {
			listeners = append(listeners, "PLAINTEXT://127.0.0.1:"+ports[i])
		}
		if strings.Contains(s.role, "controller") {
			listeners = append(listeners, "CONTROLLER://127.0.0.1:"+ports[i+shift])
		}
		settings := fmt.Sprintf(`process.roles=%s
node.id=%d
controller.quorum.voters=%s
listeners=%s
controller.listener.names=CONTROLLER
log.dirs=%s/data-%d
controlled.shutdown.enable=false
`, s.role, s.n, strings.Join(voters, ","), strings.Join(listeners, ","), dir, s.n)
		must(os.WriteFile(f.conf(s.n), []byte(settings), 0o600))
		_, err := f.tool("kafka-storage.sh", "format", "-t", "c3lzdGVtZGVzaWduMTIzNA", "-c", f.conf(s.n))
		must(err)
	}
	for _, s := range servers {
		f.start(s.n)
	}
	for _, s := range servers {
		f.ready(s.n)
	}
	return f
}

func (f *family) conf(n int) string { return fmt.Sprintf("%s/server-%d.properties", f.dir, n) }
func (f *family) out(n int) string  { return fmt.Sprintf("%s/out-%d.log", f.dir, n) }

func (f *family) tool(name string, args ...string) (string, error) {
	text, err := script(name, f.dir, args...).Output()
	return string(text), err
}

func (f *family) start(n int) {
	out, err := os.Create(f.out(n))
	must(err)
	defer out.Close()
	cmd := script("kafka-server-start.sh", fmt.Sprintf("%s/logs-%d", f.dir, n), f.conf(n))
	cmd.Stdout, cmd.Stderr = out, out
	must(cmd.Start())
	f.running[n] = cmd
}

func (f *family) ready(n int) {
	for {
		text, err := os.ReadFile(f.out(n))
		must(err)
		if strings.Contains(string(text), "Kafka Server started") {
			return
		}
		time.Sleep(200 * time.Millisecond)
	}
}

func (f *family) kill(n int) {
	must(f.running[n].Process.Kill()) // like pulling the plug
	_ = f.running[n].Wait()           // its exit code says only that it was killed
	delete(f.running, n)
}

func (f *family) close() {
	for n := range f.running {
		f.kill(n)
	}
	must(os.RemoveAll(f.dir))
}

func number(text, name string) int {
	n, err := strconv.Atoi(regexp.MustCompile(name + `:\s+(\d+)`).FindStringSubmatch(text)[1])
	must(err)
	return n
}

func (f *family) quorum() (leader, epoch int) {
	for {
		text, err := f.tool("kafka-metadata-quorum.sh", "--bootstrap-server", f.address, "describe", "--status")
		if err == nil {
			return number(text, "LeaderId"), number(text, "LeaderEpoch")
		}
	}
}

func (f *family) create(name string) string {
	client, err := kgo.NewClient(kgo.SeedBrokers(strings.Split(f.address, ",")...))
	must(err)
	defer client.Close()
	admin := kadm.NewClient(client)
	admin.SetTimeoutMillis(6000)
	for end := time.Now().Add(25 * time.Second); time.Now().Before(end); {
		soon, cancel := context.WithTimeout(context.Background(), 6*time.Second)
		_, err := admin.CreateTopic(soon, 1, 1, nil, name)
		cancel()
		if err == nil || errors.Is(err, kerr.TopicAlreadyExists) {
			return "created" // or an earlier try had worked, only its answer was lost
		}
	}
	return "no decision in 25 seconds"
}

func main() {
	f := newFamily(server{1, "broker,controller"}, server{2, "broker,controller"}, server{3, "broker,controller"})
	defer f.close()
	leader, epoch := f.quorum()
	fmt.Println("a controller leads:", leader >= 1 && leader <= 3, "  new topic:", f.create("orders"))
	f.kill(leader)
	next, nextEpoch := f.quorum()
	fmt.Println("another one leads:", next != leader, "  epoch went up:", nextEpoch > epoch,
		"  new topic:", f.create("refunds"))
	f.kill(next)
	fmt.Println("one of three left, new topic:", f.create("complaints"))
}
