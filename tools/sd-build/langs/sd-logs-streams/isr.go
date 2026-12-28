//@note The type family is the helper from the program before this one, copied into this file. The function must uses panic, so the deferred cleaning still runs.
// One partition on three brokers. Brokers die one after another, and the topic asks for two copies of each write.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	"github.com/twmb/franz-go/pkg/kadm"
	"github.com/twmb/franz-go/pkg/kerr"
	"github.com/twmb/franz-go/pkg/kgo"
)

var ctx = context.Background()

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
		//@ The voters are the servers that decide together who leads. The last setting means that we want crashes, no polite goodbyes.
		settings := fmt.Sprintf(`process.roles=%s
node.id=%d
controller.quorum.voters=%s
listeners=%s
controller.listener.names=CONTROLLER
log.dirs=%s/data-%d
controlled.shutdown.enable=false
`, s.role, s.n, strings.Join(voters, ","), strings.Join(listeners, ","), dir, s.n)
		must(os.WriteFile(f.conf(s.n), []byte(settings), 0o600))
		//@ Each server gets an empty data folder with the same cluster id.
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
	//@ The process is ended from outside and cannot tidy up.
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

func connect(address string, options ...kgo.Opt) *kgo.Client {
	client, err := kgo.NewClient(append(options, kgo.SeedBrokers(strings.Split(address, ",")...))...)
	must(err)
	return client
}

func state(admin *kadm.Client) kadm.PartitionDetail {
	for { // a dead broker does not answer, and a new topic takes a moment, so ask again
		soon, cancel := context.WithTimeout(ctx, 3*time.Second)
		answer, err := admin.Metadata(soon, "payments")
		cancel()
		if p, found := answer.Topics["payments"].Partitions[0]; err == nil && found {
			return p
		}
		time.Sleep(100 * time.Millisecond)
	}
}

func waitUntil(admin *kadm.Client, copies int) {
	for now := state(admin); len(now.ISR) != copies || now.Leader == -1; now = state(admin) {
		time.Sleep(200 * time.Millisecond)
	}
}

var promises = map[string]kgo.Acks{"all": kgo.AllISRAcks(), "1": kgo.LeaderAck()}

func write(f *family, admin *kadm.Client, text, acks string) {
	p := connect(f.address, kgo.RequiredAcks(promises[acks]), kgo.DisableIdempotentWrite(), kgo.RecordRetries(0),
		kgo.RecordDeliveryTimeout(5*time.Second)) //@ Give up after five seconds, so that a refusal becomes visible. A real producer would go on trying for two minutes.
	defer p.Close()
	saved, err := p.ProduceSync(ctx, &kgo.Record{Topic: "payments", Value: []byte(text)}).First()
	//@ The broker answers with an offset or an error name.
	var refusal *kerr.Error
	answer := ""
	if errors.As(err, &refusal) {
		answer = refusal.Message
	} else {
		must(err)
		answer = fmt.Sprint("saved at offset ", saved.Offset)
	}
	fmt.Printf("in sync %d of 3   write with acks=%s: %s\n", len(state(admin).ISR), acks, answer)
}

func main() {
	f := newFamily(server{1, "broker"}, server{2, "broker"}, server{3, "broker"}, server{9, "controller"})
	defer f.close()
	admin := kadm.NewClient(connect(f.address))
	defer admin.Close()
	//@ Three copies, and each confirmed write must be on two of them.
	_, err := admin.CreateTopic(ctx, 1, 3, map[string]*string{"min.insync.replicas": kadm.StringPtr("2")}, "payments")
	must(err)

	waitUntil(admin, 3)
	write(f, admin, "first", "all")
	firstLeader := int(state(admin).Leader)
	var others []int
	for n := 1; n <= 3; n++ {
		if n != firstLeader {
			others = append(others, n)
		}
	}
	follower, other := others[0], others[1]

	//@ First a follower dies.
	f.kill(follower)
	waitUntil(admin, 2)
	write(f, admin, "second", "all")

	//@ Then the leader. Only one broker is left.
	f.kill(firstLeader)
	waitUntil(admin, 1)
	fmt.Println("the leader died, a follower took over:", int(state(admin).Leader) == other)
	write(f, admin, "third", "all")
	//@ The same event without the promise.
	write(f, admin, "third", "1")

	//@ The old leader comes back and must follow now.
	f.start(firstLeader)
	waitUntil(admin, 2)
	fmt.Println("the old leader is back, as a follower:", int(state(admin).Leader) == other)
	write(f, admin, "fourth", "all")
}
